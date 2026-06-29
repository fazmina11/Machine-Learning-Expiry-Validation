"""
generate_dataset_versions.py
Inserts a version record into ml_shelf_life_dataset_versions
and returns the version_tag so downstream generators can stamp rows.

Usage:
    from generators.generate_dataset_versions import register_version

    version_tag = register_version(
        conn,
        version_tag="v1.0.0",
        generation_method="RULE_BASED_SYNTHETIC",
        label_source="RULE_BASED",
        expected_row_count=5000,
        notes="Initial synthetic dataset for XGBoost baseline."
    )
"""

import uuid
import logging
from datetime import date, datetime, timezone

from utils.db import get_connection, bulk_insert

log = logging.getLogger(__name__)


def register_version(
    conn,
    version_tag: str = "v1.0.0",
    generation_method: str = "RULE_BASED_SYNTHETIC",
    label_source: str = "RULE_BASED",
    expected_row_count: int = 0,
    date_range_start: date | None = None,
    date_range_end: date | None = None,
    notes: str = "",
) -> str:
    """
    Insert a dataset version record.  Returns version_tag.
    """
    row = {
        "id": str(uuid.uuid4()),
        "version_tag": version_tag,
        "generation_method": generation_method,
        "label_source": label_source,
        "row_count": expected_row_count,
        "date_range_start": date_range_start or date(2022, 1, 1),
        "date_range_end": date_range_end or date.today(),
        "notes": notes,
        "created_at": datetime.now(timezone.utc),
    }
    bulk_insert(conn, "ml_shelf_life_dataset_versions", [row])
    log.info("Registered dataset version '%s'", version_tag)
    return version_tag


def update_row_count(conn, version_tag: str, row_count: int) -> None:
    """Update the row count after generation is complete."""
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE ml_shelf_life_dataset_versions SET row_count = %s WHERE version_tag = %s",
            (row_count, version_tag),
        )
    conn.commit()
    log.info("Updated version '%s' row count to %d", version_tag, row_count)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    conn = get_connection()
    tag = register_version(
        conn,
        version_tag="v1.0.0",
        generation_method="RULE_BASED_SYNTHETIC",
        label_source="RULE_BASED",
        notes="Initial synthetic dataset – baseline XGBoost training run.",
    )
    conn.close()
    print(f"Registered version: {tag}")
