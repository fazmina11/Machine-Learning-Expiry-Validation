"""
generate_prediction_inputs.py
Generates production-style inference rows for ml_shelf_life_prediction_inputs.

Each row is identical to a training row but with:
  - target_* columns stripped
  - prediction request metadata added
  - prediction_status = 'PENDING'

Usage:
    python -m generators.generate_prediction_inputs \
        --rows 500 \
        --seed 99

Environment variables (DB connection):
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
"""

import argparse
import logging
import random
import uuid
from datetime import date, datetime, timezone

from generators.row_builder import build_row
from utils.db import get_connection, bulk_insert

log = logging.getLogger(__name__)

# Columns that exist in training but must NOT appear in prediction_inputs
_EXCLUDED_COLS = {
    "target_remaining_days",
    "target_decision",
    "target_spoilage_risk_level",
    "target_manual_review_required",
    "data_split",
    "sample_weight",
    # training-only flags kept in training table but not needed for inference
    "is_synthetic",
    "is_valid_training_row",
    "exclusion_reason",
}


def _to_prediction_input(row: dict, requested_by: str = "SYSTEM") -> dict:
    """
    Strip target columns from a training row and add prediction-input metadata.
    """
    out = {k: v for k, v in row.items() if k not in _EXCLUDED_COLS}

    # Overwrite 'id' with a fresh UUID specific to this inference request
    out["id"] = str(uuid.uuid4())
    out["prediction_request_id"] = str(uuid.uuid4())
    out["requested_by"] = requested_by
    out["request_source"] = random.choice(
        ["API_GATEWAY", "BATCH_JOB", "MOBILE_APP", "WAREHOUSE_SCANNER", "MANUAL_ENTRY"]
    )
    out["prediction_status"] = "PENDING"
    out["failure_reason"] = None
    out["requested_at"] = datetime.now(timezone.utc)
    out["created_at"] = datetime.now(timezone.utc)
    out["updated_at"] = datetime.now(timezone.utc)
    return out


def generate(
    n_rows: int = 500,
    seed: int = 99,
    batch_size: int = 250,
    version_tag: str = "v1.0.0",
    requested_by: str = "SYSTEM",
    reference_date: date | None = None,
    conn=None,
) -> int:
    close = conn is None
    if conn is None:
        conn = get_connection()

    rng = random.Random(seed)
    ref = reference_date or date.today()

    total_inserted = 0
    batch: list[dict] = []

    log.info("Generating %d prediction input rows…", n_rows)
    for i in range(1, n_rows + 1):
        training_row = build_row(rng, version_tag, "RULE_BASED", ref)
        pred_row = _to_prediction_input(training_row, requested_by)
        batch.append(pred_row)

        if len(batch) >= batch_size:
            inserted = bulk_insert(conn, "ml_shelf_life_prediction_inputs", batch)
            total_inserted += inserted
            log.info("  Flushed %d rows  (total: %d)", len(batch), total_inserted)
            batch.clear()

    if batch:
        inserted = bulk_insert(conn, "ml_shelf_life_prediction_inputs", batch)
        total_inserted += inserted

    log.info("Done. %d prediction input rows inserted.", total_inserted)
    if close:
        conn.close()
    return total_inserted


def _parse_args(argv=None):
    p = argparse.ArgumentParser(description="Generate ML prediction input rows.")
    p.add_argument("--rows",       type=int,  default=500,       help="Number of rows")
    p.add_argument("--seed",       type=int,  default=99,         help="Random seed")
    p.add_argument("--batch-size", type=int,  default=250,        help="DB insert batch size")
    p.add_argument("--version",    type=str,  default="v1.0.0",  help="Dataset version tag")
    p.add_argument("--requested-by", type=str, default="SYSTEM", help="Who requested prediction")
    return p.parse_args(argv)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        datefmt="%H:%M:%S",
    )
    args = _parse_args()
    n = generate(
        n_rows=args.rows,
        seed=args.seed,
        batch_size=args.batch_size,
        version_tag=args.version,
        requested_by=args.requested_by,
    )
    print(f"\n✓ {n} rows inserted into ml_shelf_life_prediction_inputs")
