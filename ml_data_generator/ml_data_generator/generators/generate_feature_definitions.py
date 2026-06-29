"""
generate_feature_definitions.py
Populates ml_shelf_life_feature_definitions with one row per ML feature.

Run standalone:
    python -m generators.generate_feature_definitions

Or call generate() from other scripts.
"""

import uuid
import logging
from datetime import timezone, datetime

from config.constants import FEATURE_DEFINITIONS
from utils.db import get_connection, bulk_insert

log = logging.getLogger(__name__)


def build_feature_definitions() -> list[dict]:
    rows = []
    for i, fd in enumerate(FEATURE_DEFINITIONS, start=1):
        (
            feature_name,
            data_type,
            feature_group,
            source_table,
            source_column,
            description,
            used_for_training,
            is_target,
            preprocessing_recommendation,
        ) = fd

        rows.append({
            "id": str(uuid.uuid4()),
            "feature_name": feature_name,
            "data_type": data_type,
            "feature_group": feature_group,
            "source_table": source_table,
            "source_column": source_column,
            "description": description,
            "used_for_training": used_for_training,
            "is_target_variable": is_target,
            "preprocessing_recommendation": preprocessing_recommendation,
            "display_order": i,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        })
    return rows


def generate(conn=None) -> int:
    close = conn is None
    if conn is None:
        conn = get_connection()
    try:
        rows = build_feature_definitions()
        inserted = bulk_insert(conn, "ml_shelf_life_feature_definitions", rows)
        log.info("ml_shelf_life_feature_definitions: inserted %d rows", inserted)
        return inserted
    finally:
        if close:
            conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    generate()
