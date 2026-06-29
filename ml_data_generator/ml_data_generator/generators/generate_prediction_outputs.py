"""
generate_prediction_outputs.py
Reads rows from ml_shelf_life_prediction_inputs (status = PENDING)
and generates simulated model output rows in ml_shelf_life_prediction_outputs.

In production this script would be replaced by the real ML inference pipeline.
Here it re-derives predictions using the same rule-based formulas so the
output table contains plausible, internally-consistent data.

Usage:
    python -m generators.generate_prediction_outputs \
        --limit 500 \
        --model-name XGBoost_ShelfLife \
        --model-version 1.0.0 \
        --seed 42

Environment variables (DB connection):
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
"""

import argparse
import json
import logging
import random
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from utils.db import get_connection, bulk_insert
from utils.formulas import (
    derive_target_decision,
    derive_spoilage_risk_level,
    derive_manual_review_required,
)
from config.constants import PRODUCT_CATEGORIES

log = logging.getLogger(__name__)

MODEL_NAME_DEFAULT = "XGBoost_ShelfLife"
MODEL_VERSION_DEFAULT = "1.0.0"


# ── Simulated inference ───────────────────────────────────────────────────────

def _simulate_prediction(input_row: dict, rng: random.Random) -> dict:
    """
    Derive a plausible prediction from a prediction-input row.
    Adds Gaussian noise to mimic real model error.
    """
    # ── Regression: remaining days with Gaussian noise ────────────────────────
    # We re-use q10_estimated_remaining_days from the input as the signal
    q10_est = input_row.get("q10_estimated_remaining_days") or 0
    official_sl = input_row.get("official_shelf_life_days") or 30

    # Noise: ±15% of shelf life
    noise = rng.gauss(0, official_sl * 0.15)
    predicted_remaining = max(0, int(round(q10_est + noise)))

    # Predicted expiry
    ref_date = date.today()
    predicted_expiry = ref_date + timedelta(days=predicted_remaining)

    # ── Classification: derive from predicted_remaining ───────────────────────
    category = input_row.get("category", "SNACKS")
    cfg = PRODUCT_CATEGORIES.get(category, PRODUCT_CATEGORIES["SNACKS"])

    predicted_decision = derive_target_decision(
        predicted_remaining,
        official_sl,
        cfg["priority_sale_threshold_pct"],
        cfg["rejection_threshold_pct"],
    )

    final_risk = float(input_row.get("final_risk_score") or 5.0)
    spoilage_risk = derive_spoilage_risk_level(final_risk)

    has_low_ocr = bool(input_row.get("has_low_ocr_confidence", False))
    is_damaged = bool(input_row.get("is_damaged", False))
    manual_review = derive_manual_review_required(
        predicted_decision, has_low_ocr, is_damaged, final_risk
    )

    # ── Confidence score ──────────────────────────────────────────────────────
    dq_score = float(input_row.get("data_quality_score") or 5.0)
    rule_conf = float(input_row.get("rule_confidence") or 0.8)
    confidence = round(min(1.0, max(0.0, (dq_score / 10.0) * rule_conf)), 4)

    # ── Top-features (SHAP-style mock) ────────────────────────────────────────
    feature_pool = [
        ("q10_estimated_remaining_days", round(rng.uniform(0.08, 0.25), 4)),
        ("final_risk_score",             round(rng.uniform(0.06, 0.20), 4)),
        ("shelf_life_elapsed_ratio",     round(rng.uniform(0.05, 0.18), 4)),
        ("temperature_deviation",        round(rng.uniform(0.04, 0.15), 4)),
        ("packaging_risk_score",         round(rng.uniform(0.03, 0.12), 4)),
        ("freshness_score",              round(rng.uniform(0.03, 0.10), 4)),
        ("condition_penalty_score",      round(rng.uniform(0.02, 0.09), 4)),
        ("ingredient_risk_score",        round(rng.uniform(0.02, 0.08), 4)),
        ("overall_confidence",           round(rng.uniform(0.01, 0.06), 4)),
        ("humidity_deviation",           round(rng.uniform(0.01, 0.05), 4)),
    ]
    top_features = dict(rng.sample(feature_pool, k=5))

    # ── Decision reason ───────────────────────────────────────────────────────
    reason_map = {
        "ACCEPTED": (
            f"Product has {predicted_remaining}d remaining (>{int(official_sl * cfg['priority_sale_threshold_pct'])}d threshold). "
            f"Risk score {final_risk:.1f}/10. No critical issues detected."
        ),
        "PRIORITY_SALE": (
            f"Only {predicted_remaining}d remaining. Approaching priority-sale window. "
            f"Risk score {final_risk:.1f}/10."
        ),
        "REJECTED": (
            f"Predicted {predicted_remaining}d remaining falls below rejection threshold. "
            f"Risk score {final_risk:.1f}/10. "
            + ("Low OCR confidence. " if has_low_ocr else "")
            + ("Physical damage detected." if is_damaged else "")
        ),
    }

    now = datetime.now(timezone.utc)
    success = rng.random() > 0.02  # 98% success rate

    return {
        "id": str(uuid.uuid4()),
        "prediction_input_id": input_row.get("id"),
        "inventory_item_id": input_row.get("source_inventory_item_id"),
        "product_id": input_row.get("source_product_id"),
        "model_name": MODEL_NAME_DEFAULT,
        "model_version": MODEL_VERSION_DEFAULT,
        "predicted_remaining_days": predicted_remaining if success else None,
        "predicted_expiry_date": predicted_expiry if success else None,
        "predicted_decision": predicted_decision if success else None,
        "spoilage_risk_level": spoilage_risk if success else None,
        "manual_review_required": manual_review if success else None,
        "confidence_score": confidence if success else None,
        "decision_reason": reason_map.get(predicted_decision) if success else None,
        "top_features": json.dumps(top_features) if success else None,
        "raw_prediction_payload": json.dumps({
            "regression_output": predicted_remaining,
            "classification_probas": {
                "ACCEPTED": round(rng.uniform(0.0, 1.0), 4),
                "PRIORITY_SALE": round(rng.uniform(0.0, 0.5), 4),
                "REJECTED": round(rng.uniform(0.0, 0.5), 4),
            },
            "model": f"{MODEL_NAME_DEFAULT}@{MODEL_VERSION_DEFAULT}",
        }) if success else None,
        "prediction_status": "SUCCESS" if success else "FAILED",
        "failure_reason": None if success else "INTERNAL_MODEL_ERROR",
        "predicted_at": now,
        "created_at": now,
        "updated_at": now,
    }


def _fetch_pending_inputs(conn, limit: int) -> list[dict]:
    """Return up to *limit* PENDING rows from ml_shelf_life_prediction_inputs."""
    from psycopg2.extras import RealDictCursor
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT * FROM ml_shelf_life_prediction_inputs
            WHERE prediction_status = 'PENDING'
            ORDER BY requested_at ASC
            LIMIT %s
            """,
            (limit,),
        )
        return [dict(r) for r in cur.fetchall()]


def _mark_inputs_processed(conn, ids: list[str]) -> None:
    if not ids:
        return
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE ml_shelf_life_prediction_inputs
               SET prediction_status = 'PROCESSED',
                   updated_at = NOW()
             WHERE id = ANY(%s::uuid[])
            """,
            (ids,),
        )
    conn.commit()


def generate(
    limit: int = 500,
    seed: int = 42,
    batch_size: int = 250,
    conn=None,
) -> int:
    close = conn is None
    if conn is None:
        conn = get_connection()

    rng = random.Random(seed)
    input_rows = _fetch_pending_inputs(conn, limit)

    if not input_rows:
        log.info("No PENDING prediction inputs found.")
        if close:
            conn.close()
        return 0

    log.info("Processing %d prediction input rows…", len(input_rows))

    output_batch: list[dict] = []
    processed_ids: list[str] = []

    for row in input_rows:
        output = _simulate_prediction(row, rng)
        output_batch.append(output)
        processed_ids.append(str(row["id"]))

        if len(output_batch) >= batch_size:
            bulk_insert(conn, "ml_shelf_life_prediction_outputs", output_batch)
            _mark_inputs_processed(conn, processed_ids)
            log.info("  Flushed %d outputs", len(output_batch))
            output_batch.clear()
            processed_ids.clear()

    if output_batch:
        bulk_insert(conn, "ml_shelf_life_prediction_outputs", output_batch)
        _mark_inputs_processed(conn, processed_ids)

    total = len(input_rows)
    log.info("Done. %d prediction outputs inserted.", total)
    if close:
        conn.close()
    return total


def _parse_args(argv=None):
    p = argparse.ArgumentParser(description="Generate ML prediction output rows.")
    p.add_argument("--limit",      type=int, default=500,   help="Max input rows to process")
    p.add_argument("--seed",       type=int, default=42,    help="Random seed")
    p.add_argument("--batch-size", type=int, default=250,   help="DB insert batch size")
    return p.parse_args(argv)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    args = _parse_args()
    n = generate(limit=args.limit, seed=args.seed, batch_size=args.batch_size)
    print(f"\n✓ {n} prediction outputs inserted into ml_shelf_life_prediction_outputs")
