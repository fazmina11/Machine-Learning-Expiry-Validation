"""
run_all.py
Master orchestrator — populates all 6 ML tables in the correct order.

Dependency order:
    1. ml_shelf_life_label_rules              (category-level labelling rules)
    2. ml_shelf_life_feature_definitions      (feature catalogue)
    3. ml_shelf_life_dataset_versions         (version record, created by training generator)
    4. ml_shelf_life_training_dataset         (main flat training table)
    5. ml_shelf_life_prediction_inputs        (inference input rows)
    6. ml_shelf_life_prediction_outputs       (simulated model outputs, reads from step 5)

Usage:
    python run_all.py                           # defaults: 5000 training rows
    python run_all.py --rows 20000 --seed 7     # larger dataset
    python run_all.py --skip-training           # skip training data, gen predictions only
    python run_all.py --dry-run                 # print plan, do not touch DB

Environment variables (DB connection):
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
"""

import argparse
import logging
import sys
import time
from datetime import date

from utils.db import get_connection

log = logging.getLogger(__name__)


def run_all(
    n_training_rows: int = 5000,
    n_prediction_rows: int = 500,
    seed: int = 42,
    version_tag: str = "v1.0.0",
    batch_size: int = 500,
    label_source: str = "RULE_BASED",
    skip_training: bool = False,
    skip_predictions: bool = False,
    dry_run: bool = False,
) -> dict:
    """
    Run all generators.  Returns a summary dict.
    """
    results: dict = {}

    if dry_run:
        print("\n── DRY RUN ─────────────────────────────────────────────────")
        print(f"  Version tag       : {version_tag}")
        print(f"  Training rows     : {n_training_rows}")
        print(f"  Prediction inputs : {n_prediction_rows}")
        print(f"  Seed              : {seed}")
        print(f"  Batch size        : {batch_size}")
        print(f"  Label source      : {label_source}")
        print("  (No DB writes performed)\n")
        return {"dry_run": True}

    conn = get_connection()

    try:
        # ── Step 1: Label rules ───────────────────────────────────────────────
        log.info("═══ Step 1/6: Generating label rules ═══")
        from generators.generate_label_rules import generate as gen_rules
        t0 = time.perf_counter()
        results["label_rules"] = gen_rules(conn)
        log.info("  ✓  %d rows  (%.1fs)", results["label_rules"], time.perf_counter() - t0)

        # ── Step 2: Feature definitions ───────────────────────────────────────
        log.info("═══ Step 2/6: Generating feature definitions ═══")
        from generators.generate_feature_definitions import generate as gen_features
        t0 = time.perf_counter()
        results["feature_definitions"] = gen_features(conn)
        log.info("  ✓  %d rows  (%.1fs)", results["feature_definitions"], time.perf_counter() - t0)

        # ── Step 3 + 4: Training dataset ──────────────────────────────────────
        if not skip_training:
            log.info("═══ Step 3–4/6: Generating training dataset (%d rows) ═══", n_training_rows)
            from generators.generate_training_dataset import generate as gen_training
            t0 = time.perf_counter()
            results["training_rows"] = gen_training(
                n_rows=n_training_rows,
                version_tag=version_tag,
                seed=seed,
                batch_size=batch_size,
                label_source=label_source,
                conn=conn,
            )
            log.info("  ✓  %d rows  (%.1fs)", results["training_rows"], time.perf_counter() - t0)
        else:
            log.info("  Skipping training dataset generation.")
            results["training_rows"] = 0

        # ── Step 5: Prediction inputs ─────────────────────────────────────────
        if not skip_predictions:
            log.info("═══ Step 5/6: Generating prediction inputs (%d rows) ═══", n_prediction_rows)
            from generators.generate_prediction_inputs import generate as gen_inputs
            t0 = time.perf_counter()
            results["prediction_inputs"] = gen_inputs(
                n_rows=n_prediction_rows,
                seed=seed + 100,
                batch_size=batch_size // 2,
                version_tag=version_tag,
                conn=conn,
            )
            log.info("  ✓  %d rows  (%.1fs)", results["prediction_inputs"], time.perf_counter() - t0)

            # ── Step 6: Prediction outputs ────────────────────────────────────
            log.info("═══ Step 6/6: Generating prediction outputs ═══")
            from generators.generate_prediction_outputs import generate as gen_outputs
            t0 = time.perf_counter()
            results["prediction_outputs"] = gen_outputs(
                limit=n_prediction_rows,
                seed=seed,
                batch_size=batch_size // 2,
                conn=conn,
            )
            log.info("  ✓  %d rows  (%.1fs)", results["prediction_outputs"], time.perf_counter() - t0)
        else:
            log.info("  Skipping prediction generation.")
            results["prediction_inputs"] = 0
            results["prediction_outputs"] = 0

    finally:
        conn.close()

    return results


def _parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Orchestrate all ML shelf-life data generators.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("--rows",             type=int,  default=5000,       help="Training rows to generate")
    p.add_argument("--prediction-rows",  type=int,  default=500,        help="Prediction input rows to generate")
    p.add_argument("--seed",             type=int,  default=42,         help="Global random seed")
    p.add_argument("--version",          type=str,  default="v1.0.0",  help="Dataset version tag")
    p.add_argument("--batch-size",       type=int,  default=500,        help="DB insert batch size")
    p.add_argument("--label-source",     type=str,  default="RULE_BASED",
                   choices=["RULE_BASED", "MANUAL_REVIEW", "ML_INFERRED", "HYBRID"])
    p.add_argument("--skip-training",    action="store_true",           help="Skip training dataset generation")
    p.add_argument("--skip-predictions", action="store_true",           help="Skip prediction rows generation")
    p.add_argument("--dry-run",          action="store_true",           help="Print plan only, no DB writes")
    return p.parse_args(argv)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%H:%M:%S",
        stream=sys.stdout,
    )

    args = _parse_args()

    summary = run_all(
        n_training_rows=args.rows,
        n_prediction_rows=args.prediction_rows,
        seed=args.seed,
        version_tag=args.version,
        batch_size=args.batch_size,
        label_source=args.label_source,
        skip_training=args.skip_training,
        skip_predictions=args.skip_predictions,
        dry_run=args.dry_run,
    )

    if not args.dry_run:
        print("\n── Generation Summary ───────────────────────────────────────")
        for table, count in summary.items():
            print(f"  {table:<30} {count:>6} rows")
        print()
