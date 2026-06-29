"""
generate_training_dataset.py
Generates rows for ml_shelf_life_training_dataset.

Usage:
    python -m generators.generate_training_dataset \
        --rows 10000 \
        --version v1.0.0 \
        --seed 42 \
        --batch-size 500

Environment variables (DB connection):
    DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
"""

import argparse
import logging
import random
import sys
from datetime import date, datetime, timezone

from generators.row_builder import build_row
from generators.generate_dataset_versions import register_version, update_row_count
from utils.db import get_connection, bulk_insert

log = logging.getLogger(__name__)


def generate(
    n_rows: int = 5000,
    version_tag: str = "v1.0.0",
    seed: int = 42,
    batch_size: int = 500,
    label_source: str = "RULE_BASED",
    reference_date: date | None = None,
    conn=None,
) -> int:
    """
    Generate *n_rows* training rows and insert them into
    ml_shelf_life_training_dataset.  Returns actual rows inserted.
    """
    close = conn is None
    if conn is None:
        conn = get_connection()

    rng = random.Random(seed)
    ref = reference_date or date.today()

    # Register version first (idempotent via ON CONFLICT DO NOTHING)
    register_version(
        conn,
        version_tag=version_tag,
        generation_method="RULE_BASED_SYNTHETIC",
        label_source=label_source,
        expected_row_count=n_rows,
        date_range_start=date(2022, 1, 1),
        date_range_end=ref,
        notes=f"Generated {n_rows} synthetic rows. Seed={seed}.",
    )

    total_inserted = 0
    batch: list[dict] = []

    log.info("Generating %d training rows (batch_size=%d)…", n_rows, batch_size)
    for i in range(1, n_rows + 1):
        row = build_row(rng, version_tag, label_source, ref)
        batch.append(row)

        if len(batch) >= batch_size:
            inserted = bulk_insert(conn, "ml_shelf_life_training_dataset", batch)
            total_inserted += inserted
            log.info("  Inserted batch %d / ~%d  (total so far: %d)",
                     i // batch_size, n_rows // batch_size, total_inserted)
            batch.clear()

    # Flush remaining rows
    if batch:
        inserted = bulk_insert(conn, "ml_shelf_life_training_dataset", batch)
        total_inserted += inserted

    update_row_count(conn, version_tag, total_inserted)
    log.info("Done. Total rows inserted: %d", total_inserted)

    if close:
        conn.close()
    return total_inserted


def _parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Generate synthetic ML shelf-life training data."
    )
    p.add_argument("--rows",       type=int,   default=5000,       help="Number of rows to generate")
    p.add_argument("--version",    type=str,   default="v1.0.0",   help="Dataset version tag")
    p.add_argument("--seed",       type=int,   default=42,          help="Random seed for reproducibility")
    p.add_argument("--batch-size", type=int,   default=500,         help="DB insert batch size")
    p.add_argument("--label-source", type=str, default="RULE_BASED",
                   choices=["RULE_BASED", "MANUAL_REVIEW", "ML_INFERRED", "HYBRID"])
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
        version_tag=args.version,
        seed=args.seed,
        batch_size=args.batch_size,
        label_source=args.label_source,
    )
    print(f"\n✓ {n} rows inserted into ml_shelf_life_training_dataset")
