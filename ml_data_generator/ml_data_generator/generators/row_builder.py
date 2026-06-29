"""
row_builder.py
Builds a single fully-featured training row dict from randomised inputs.

All stochastic choices live here so that:
  1. Tests can call build_row() with a seeded rng.
  2. The main generator only needs to call build_row() in a loop.
"""

import uuid
import random
import json
from datetime import date, datetime, timedelta, timezone
from typing import Any

from config.constants import (
    PRODUCT_CATEGORIES,
    PACKAGING_TYPES,
    BARRIER_SCORES,
    OCR_ENGINES,
    WAREHOUSE_ZONES,
    OBSERVED_CONDITIONS,
    COUNTRIES,
    BRANDS,
    MANUFACTURERS,
    COMMON_INGREDIENTS,
    COMMON_PRESERVATIVES,
    HIGH_RISK_INGREDIENTS,
    TARGET_DECISIONS,
    DATA_SPLITS,
    LABEL_SOURCES,
)
from utils.formulas import (
    q10_spoilage_factor,
    q10_estimated_remaining_days,
    oxygen_protection_score,
    moisture_protection_score,
    light_protection_score,
    temperature_risk_score,
    humidity_risk_score,
    storage_risk_score,
    freshness_score,
    condition_penalty_score,
    opened_penalty_score,
    data_quality_score,
    ingredient_risk_score,
    preservative_effect_score,
    final_risk_score,
    derive_target_decision,
    derive_spoilage_risk_level,
    derive_manual_review_required,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _rng_date(rng: random.Random, start: date, end: date) -> date:
    delta = (end - start).days
    return start + timedelta(days=rng.randint(0, delta))


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def _data_split(rng: random.Random) -> str:
    return rng.choices(["TRAIN", "VAL", "TEST"], weights=[0.70, 0.15, 0.15])[0]


# ── Main row builder ──────────────────────────────────────────────────────────

def build_row(
    rng: random.Random,
    dataset_version: str,
    label_source: str = "RULE_BASED",
    reference_date: date | None = None,
) -> dict[str, Any]:
    """
    Build one flat training-dataset row.  Returns a dict whose keys
    match the columns of ml_shelf_life_training_dataset.
    """
    ref = reference_date or date.today()

    # ── 1. Pick category and product configuration ────────────────────────────
    category = rng.choice(list(PRODUCT_CATEGORIES.keys()))
    cfg = PRODUCT_CATEGORIES[category]

    shelf_life_min, shelf_life_max = cfg["base_shelf_life_range"]
    official_shelf_life_days = rng.randint(shelf_life_min, shelf_life_max)

    ideal_temp = round(rng.uniform(*cfg["ideal_temp_range"]), 1)
    ideal_humidity = round(rng.uniform(*cfg["ideal_humidity_range"]), 1)
    q10 = cfg["q10_value"]
    perishability = cfg["perishability_score"]
    storage_type_default = rng.choice(cfg["storage_types"])

    # ── 2. Dates ──────────────────────────────────────────────────────────────
    mfg_date = _rng_date(rng, date(2022, 1, 1), ref)
    expiry_date = mfg_date + timedelta(days=official_shelf_life_days)

    # Intake anywhere between mfg and expiry (but not past expiry)
    max_intake_offset = min((expiry_date - mfg_date).days, (ref - mfg_date).days)
    intake_offset = rng.randint(0, max(0, max_intake_offset))
    intake_date = mfg_date + timedelta(days=intake_offset)

    days_since_mfg = (ref - mfg_date).days
    official_remaining_days = max(0, (expiry_date - ref).days)
    shelf_life_elapsed_ratio = round(
        _clamp(days_since_mfg / official_shelf_life_days, 0.0, 1.2), 4
    )

    is_opened = rng.random() < 0.25
    opened_at = (
        intake_date + timedelta(days=rng.randint(0, max(1, (ref - intake_date).days)))
        if is_opened
        else None
    )

    # ── 3. Product identifiers ────────────────────────────────────────────────
    product_name = f"{rng.choice(BRANDS)} {category.replace('_',' ').title()} {rng.randint(100, 999)}"
    brand = rng.choice(BRANDS)
    sku = f"SKU-{rng.randint(10000, 99999)}"
    barcode = "".join([str(rng.randint(0, 9)) for _ in range(13)])
    product_form = rng.choice(cfg["product_forms"])
    manufacturer = rng.choice(MANUFACTURERS)
    country = rng.choice(COUNTRIES)
    net_quantity = round(rng.uniform(50.0, 5000.0), 2)
    allergen_info = rng.choice(
        ["CONTAINS GLUTEN", "CONTAINS DAIRY", "CONTAINS NUTS", "MAY CONTAIN SOY", "NONE", ""]
    )

    # ── 4. Storage / environment ──────────────────────────────────────────────
    warehouse_id = f"WH-{rng.randint(1, 10):02d}"
    zone = rng.choice(WAREHOUSE_ZONES)
    storage_type = storage_type_default

    temp_deviation_raw = rng.gauss(0, 4.0)
    actual_temp = round(ideal_temp + temp_deviation_raw, 2)
    humidity_deviation_raw = rng.gauss(0, 8.0)
    actual_humidity = round(_clamp(ideal_humidity + humidity_deviation_raw, 5.0, 99.0), 2)

    temp_dev = round(actual_temp - ideal_temp, 2)
    hum_dev = round(actual_humidity - ideal_humidity, 2)

    is_temp_abuse = abs(temp_dev) > 8.0
    is_hum_abuse = abs(hum_dev) > 20.0

    external_temp = round(rng.uniform(5.0, 45.0), 2)
    external_humidity = round(rng.uniform(20.0, 95.0), 2)
    heatwave = external_temp > 38.0
    temp_inside_outside_diff = round(actual_temp - external_temp, 2)

    cold_chain_break = (
        storage_type in ("REFRIGERATED", "FROZEN")
        and (is_temp_abuse or heatwave)
    )

    # ── 5. Packaging ──────────────────────────────────────────────────────────
    pkg_name = rng.choice(list(PACKAGING_TYPES.keys()))
    pkg = PACKAGING_TYPES[pkg_name]

    seal_type = rng.choice(pkg["seal_types"])
    is_resealable = pkg["is_resealable"]
    pkg_risk = float(pkg["packaging_risk_score"])
    oxy_score = oxygen_protection_score(pkg["oxygen_barrier"])
    moist_score = moisture_protection_score(pkg["moisture_barrier"])
    light_score = light_protection_score(pkg["light_exposure"])

    # ── 6. Ingredients ────────────────────────────────────────────────────────
    n_ingredients = rng.randint(3, 25)
    ingredients_list = rng.sample(COMMON_INGREDIENTS, min(n_ingredients, len(COMMON_INGREDIENTS)))

    high_risk_flag = rng.random() < 0.15
    if high_risk_flag:
        ingredients_list.insert(0, rng.choice(HIGH_RISK_INGREDIENTS))

    n_preservatives = rng.randint(0, 5)
    has_preservatives = n_preservatives > 0
    preservatives_list = (
        rng.sample(COMMON_PRESERVATIVES, min(n_preservatives, len(COMMON_PRESERVATIVES)))
        if has_preservatives
        else []
    )
    ingredients_raw = ", ".join(ingredients_list + preservatives_list)

    ing_risk = ingredient_risk_score(len(ingredients_list), high_risk_flag, has_preservatives)
    pres_effect = preservative_effect_score(n_preservatives)

    # ── 7. OCR & data quality ─────────────────────────────────────────────────
    ocr_engine = rng.choice(OCR_ENGINES)
    overall_conf = round(_clamp(rng.gauss(0.82, 0.12), 0.30, 1.00), 4)
    date_parse_conf = round(_clamp(rng.gauss(0.78, 0.15), 0.20, 1.00), 4)

    has_missing_mfg = overall_conf < 0.55 and rng.random() < 0.4
    has_missing_expiry = overall_conf < 0.50 and rng.random() < 0.5
    has_low_ocr = overall_conf < 0.70

    detected_mfg_text = (
        mfg_date.strftime("%d/%m/%Y") if not has_missing_mfg
        else rng.choice(["??/??/????", "N/A", ""])
    )
    detected_expiry_text = (
        expiry_date.strftime("%d/%m/%Y") if not has_missing_expiry
        else rng.choice(["??/??/????", "BEST BEFORE ??", ""])
    )

    dq_score = data_quality_score(overall_conf, has_missing_mfg, has_missing_expiry)

    # ── 8. Condition ──────────────────────────────────────────────────────────
    condition = rng.choices(
        OBSERVED_CONDITIONS,
        weights=[0.20, 0.35, 0.25, 0.10, 0.07, 0.03],
    )[0]
    quality_score_val = round(
        {"EXCELLENT": 9.5, "GOOD": 7.5, "FAIR": 5.5,
         "POOR": 3.5, "DAMAGED": 1.5, "SPOILED": 0.0}[condition]
        + rng.gauss(0, 0.3), 2
    )
    quality_score_val = round(_clamp(quality_score_val, 0.0, 10.0), 2)
    is_damaged = condition in ("DAMAGED", "SPOILED")
    is_spoiled_at_intake = condition == "SPOILED"

    # ── 9. Shelf-life rule estimates ──────────────────────────────────────────
    rule_conf = round(_clamp(rng.gauss(0.80, 0.10), 0.40, 1.00), 4)
    rule_est_min = int(official_shelf_life_days * 0.85)
    rule_est_max = int(official_shelf_life_days * 1.05)
    base_sl_days = official_shelf_life_days

    spf = q10_spoilage_factor(actual_temp, ideal_temp, q10)
    q10_remaining = q10_estimated_remaining_days(official_remaining_days, spf)

    # ── 10. Engineered features ───────────────────────────────────────────────
    t_risk = temperature_risk_score(actual_temp, ideal_temp)
    h_risk = humidity_risk_score(actual_humidity, ideal_humidity)
    s_risk = storage_risk_score(t_risk, h_risk)
    fresh = freshness_score(shelf_life_elapsed_ratio)
    cond_pen = condition_penalty_score(condition)
    open_pen = opened_penalty_score(is_opened)

    f_risk = final_risk_score(
        s_risk, pkg_risk, ing_risk, cond_pen, open_pen, fresh, spf
    )

    # ── 11. Targets ───────────────────────────────────────────────────────────
    effective_remaining = q10_remaining
    if is_spoiled_at_intake:
        effective_remaining = 0
    elif is_damaged:
        effective_remaining = max(0, int(effective_remaining * 0.5))
    elif is_opened:
        effective_remaining = max(0, int(effective_remaining * 0.7))

    target_remaining = effective_remaining

    decision = derive_target_decision(
        target_remaining,
        official_shelf_life_days,
        cfg["priority_sale_threshold_pct"],
        cfg["rejection_threshold_pct"],
    )
    spoilage_risk = derive_spoilage_risk_level(f_risk)
    manual_review = derive_manual_review_required(decision, has_low_ocr, is_damaged, f_risk)

    # ── 12. Training utility ──────────────────────────────────────────────────
    is_synthetic = True
    is_valid = not (has_missing_mfg and has_missing_expiry and has_low_ocr)
    exclusion_reason = None if is_valid else "BOTH_DATES_MISSING_LOW_OCR"

    # Oversample PRIORITY_SALE and REJECTED for class balance
    weight_map = {"ACCEPTED": 1.0, "PRIORITY_SALE": 2.5, "REJECTED": 3.0}
    sample_weight = weight_map.get(decision, 1.0)

    now = datetime.now(timezone.utc)

    return {
        # ── identifiers ──────────────────────────────────────────────────────
        "id": str(uuid.uuid4()),
        "dataset_version": dataset_version,
        "source_inventory_item_id": str(uuid.uuid4()),
        "source_product_id": str(uuid.uuid4()),
        "source_barcode_scan_id": str(uuid.uuid4()),
        "source_ocr_result_id": str(uuid.uuid4()),
        "source_storage_context_id": str(uuid.uuid4()),
        "generated_at": now,
        "data_split": _data_split(rng),
        "label_source": label_source,
        # ── product features ─────────────────────────────────────────────────
        "product_name": product_name,
        "brand": brand,
        "sku": sku,
        "barcode": barcode,
        "category": category,
        "product_form": product_form,
        "default_storage_type": storage_type_default,
        "manufacturer_name": manufacturer,
        "country_of_origin": country,
        "net_quantity": net_quantity,
        "allergen_info": allergen_info,
        # ── date / expiry features ───────────────────────────────────────────
        "manufacturing_date": mfg_date,
        "expiry_date": expiry_date,
        "intake_at": intake_date,
        "opened_at": opened_at,
        "is_opened": is_opened,
        "days_since_mfg": days_since_mfg,
        "official_shelf_life_days": official_shelf_life_days,
        "official_remaining_days": official_remaining_days,
        "shelf_life_elapsed_ratio": shelf_life_elapsed_ratio,
        # ── storage / environment ────────────────────────────────────────────
        "warehouse_id": warehouse_id,
        "zone": zone,
        "storage_type": storage_type,
        "temperature_celsius": actual_temp,
        "humidity_percent": actual_humidity,
        "ideal_temperature_celsius": ideal_temp,
        "ideal_humidity_percent": ideal_humidity,
        "temperature_deviation": temp_dev,
        "humidity_deviation": hum_dev,
        "is_temperature_abuse": is_temp_abuse,
        "is_humidity_abuse": is_hum_abuse,
        "external_temperature_celsius": external_temp,
        "external_humidity_percent": external_humidity,
        "heatwave_indicator": heatwave,
        "temperature_difference_inside_outside": temp_inside_outside_diff,
        # ── packaging ────────────────────────────────────────────────────────
        "packaging_type": pkg_name,
        "seal_type": seal_type,
        "is_resealable": is_resealable,
        "light_exposure_level": pkg["light_exposure"],
        "oxygen_barrier_level": pkg["oxygen_barrier"],
        "moisture_barrier_level": pkg["moisture_barrier"],
        "packaging_risk_score": pkg_risk,
        "oxygen_protection_score": oxy_score,
        "moisture_protection_score": moist_score,
        "light_protection_score": light_score,
        # ── ingredients ──────────────────────────────────────────────────────
        "ingredient_count": len(ingredients_list),
        "preservative_count": n_preservatives,
        "has_preservatives": has_preservatives,
        "ingredient_risk_score": ing_risk,
        "preservative_effect_score": pres_effect,
        "high_risk_ingredient_flag": high_risk_flag,
        "ingredients_raw_text": ingredients_raw,
        # ── OCR & data quality ───────────────────────────────────────────────
        "ocr_engine": ocr_engine,
        "overall_confidence": overall_conf,
        "date_parse_confidence": date_parse_conf,
        "detected_mfg_text": detected_mfg_text,
        "detected_expiry_text": detected_expiry_text,
        "has_missing_mfg_date": has_missing_mfg,
        "has_missing_expiry_date": has_missing_expiry,
        "has_low_ocr_confidence": has_low_ocr,
        "data_quality_score": dq_score,
        # ── condition ────────────────────────────────────────────────────────
        "observed_condition": condition,
        "quality_score": quality_score_val,
        "is_damaged": is_damaged,
        "is_spoiled_at_intake": is_spoiled_at_intake,
        # ── shelf-life rule features ─────────────────────────────────────────
        "rule_estimated_min_days": rule_est_min,
        "rule_estimated_max_days": rule_est_max,
        "rule_confidence": rule_conf,
        "base_shelf_life_days": base_sl_days,
        "q10_value": q10,
        "q10_spoilage_factor": spf,
        "q10_estimated_remaining_days": q10_remaining,
        # ── engineered features ──────────────────────────────────────────────
        "storage_risk_score": s_risk,
        "temperature_risk_score": t_risk,
        "humidity_risk_score": h_risk,
        "freshness_score": fresh,
        "product_perishability_score": float(perishability),
        "cold_chain_break_flag": cold_chain_break,
        "opened_penalty_score": open_pen,
        "condition_penalty_score": cond_pen,
        "final_risk_score": f_risk,
        # ── targets ──────────────────────────────────────────────────────────
        "target_remaining_days": target_remaining,
        "target_decision": decision,
        "target_spoilage_risk_level": spoilage_risk,
        "target_manual_review_required": manual_review,
        # ── training utility ─────────────────────────────────────────────────
        "sample_weight": sample_weight,
        "is_synthetic": is_synthetic,
        "is_valid_training_row": is_valid,
        "exclusion_reason": exclusion_reason,
        "created_at": now,
        "updated_at": now,
    }
