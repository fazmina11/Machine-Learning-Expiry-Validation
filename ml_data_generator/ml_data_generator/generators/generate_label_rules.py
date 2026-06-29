"""
generate_label_rules.py
Populates ml_shelf_life_label_rules from the PRODUCT_CATEGORIES constant.

Run standalone:
    python -m generators.generate_label_rules

Or call generate() from other scripts.
"""

import uuid
import logging
from datetime import timezone, datetime

from config.constants import PRODUCT_CATEGORIES, STORAGE_TYPES
from utils.db import get_connection, bulk_insert

log = logging.getLogger(__name__)


def build_label_rules() -> list[dict]:
    rows = []
    for category, cfg in PRODUCT_CATEGORIES.items():
        for storage_type in cfg["storage_types"]:
            min_days, max_days = cfg["base_shelf_life_range"]
            ideal_temp_low, ideal_temp_high = cfg["ideal_temp_range"]
            ideal_hum_low, ideal_hum_high = cfg["ideal_humidity_range"]

            ideal_temp = round((ideal_temp_low + ideal_temp_high) / 2, 1)
            ideal_humidity = round((ideal_hum_low + ideal_hum_high) / 2, 1)

            priority_pct = cfg["priority_sale_threshold_pct"]
            reject_pct = cfg["rejection_threshold_pct"]

            priority_days = int(max_days * priority_pct)
            reject_days = int(max_days * reject_pct)

            rows.append({
                "id": str(uuid.uuid4()),
                "category": category,
                "storage_type": storage_type,
                "base_shelf_life_min_days": min_days,
                "base_shelf_life_max_days": max_days,
                "ideal_temperature_celsius": ideal_temp,
                "ideal_humidity_percent": ideal_humidity,
                "q10_value": cfg["q10_value"],
                "priority_sale_threshold_days": priority_days,
                "rejection_threshold_days": reject_days,
                "priority_sale_threshold_pct": priority_pct,
                "rejection_threshold_pct": reject_pct,
                "rule_notes": (
                    f"{category} stored as {storage_type}. "
                    f"Ideal conditions: {ideal_temp}°C, {ideal_humidity}% RH. "
                    f"Q10={cfg['q10_value']}. "
                    f"Priority sale at <{int(priority_pct*100)}% remaining life "
                    f"({priority_days}d), reject at <{int(reject_pct*100)}% "
                    f"({reject_days}d)."
                ),
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
            })
    return rows


def generate(conn=None) -> int:
    close = conn is None
    if conn is None:
        conn = get_connection()
    try:
        rows = build_label_rules()
        inserted = bulk_insert(conn, "ml_shelf_life_label_rules", rows)
        log.info("ml_shelf_life_label_rules: inserted %d rows", inserted)
        return inserted
    finally:
        if close:
            conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    generate()
