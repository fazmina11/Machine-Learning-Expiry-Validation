"""
formulas.py
Pure-function helpers for shelf-life computations.

All functions are deterministic given their inputs so they can be
unit-tested independently of database access.
"""

import math
from config.constants import BARRIER_SCORES, LIGHT_EXPOSURE_SCORES


# ── Q10 Model ─────────────────────────────────────────────────────────────────

def q10_spoilage_factor(
    actual_temp: float,
    ideal_temp: float,
    q10: float,
) -> float:
    """
    Compute the Q10-based spoilage acceleration factor.

    factor = Q10 ^ ((actual_temp - ideal_temp) / 10)

    A factor > 1 means faster spoilage; < 1 means slower.
    """
    delta = actual_temp - ideal_temp
    return round(q10 ** (delta / 10.0), 4)


def q10_estimated_remaining_days(
    official_remaining_days: int,
    spoilage_factor: float,
) -> int:
    """
    Estimate remaining days after applying the Q10 acceleration factor.
    Clamps result to 0.
    """
    if spoilage_factor <= 0:
        return 0
    adjusted = official_remaining_days / spoilage_factor
    return max(0, int(round(adjusted)))


# ── Packaging scores ──────────────────────────────────────────────────────────

def oxygen_protection_score(oxygen_barrier_level: str) -> float:
    return float(BARRIER_SCORES.get(oxygen_barrier_level.upper(), 5))


def moisture_protection_score(moisture_barrier_level: str) -> float:
    return float(BARRIER_SCORES.get(moisture_barrier_level.upper(), 5))


def light_protection_score(light_exposure_level: str) -> float:
    return float(LIGHT_EXPOSURE_SCORES.get(light_exposure_level.upper(), 5))


# ── Storage risk ──────────────────────────────────────────────────────────────

def temperature_risk_score(
    actual_temp: float, ideal_temp: float, tolerance: float = 5.0
) -> float:
    """
    Maps temperature deviation to a 0–10 risk score.
    Deviation within ±tolerance → 0.  Deviation ≥ 3×tolerance → 10.
    """
    deviation = abs(actual_temp - ideal_temp)
    risk = min(10.0, (deviation / (3.0 * tolerance)) * 10.0)
    return round(risk, 2)


def humidity_risk_score(
    actual_humidity: float, ideal_humidity: float, tolerance: float = 10.0
) -> float:
    deviation = abs(actual_humidity - ideal_humidity)
    risk = min(10.0, (deviation / (3.0 * tolerance)) * 10.0)
    return round(risk, 2)


def storage_risk_score(temp_risk: float, humidity_risk: float) -> float:
    return round((temp_risk * 0.6 + humidity_risk * 0.4), 2)


# ── Freshness & perishability ─────────────────────────────────────────────────

def freshness_score(elapsed_ratio: float) -> float:
    """
    10 = perfectly fresh (elapsed_ratio ≈ 0).
    0  = fully consumed shelf life (elapsed_ratio ≈ 1.0+).
    """
    return round(max(0.0, min(10.0, (1.0 - elapsed_ratio) * 10.0)), 2)


# ── Penalty scores ────────────────────────────────────────────────────────────

CONDITION_PENALTY_MAP = {
    "EXCELLENT": 0.0,
    "GOOD": 1.0,
    "FAIR": 3.0,
    "POOR": 6.0,
    "DAMAGED": 8.5,
    "SPOILED": 10.0,
}

def condition_penalty_score(observed_condition: str) -> float:
    return CONDITION_PENALTY_MAP.get(observed_condition.upper(), 5.0)


def opened_penalty_score(is_opened: bool) -> float:
    return 4.0 if is_opened else 0.0


# ── Data quality ──────────────────────────────────────────────────────────────

def data_quality_score(
    overall_confidence: float,
    has_missing_mfg: bool,
    has_missing_expiry: bool,
) -> float:
    """
    Composite data quality score (0–10).
    Starts from OCR confidence, deducts for missing critical dates.
    """
    score = overall_confidence * 10.0
    if has_missing_mfg:
        score -= 2.5
    if has_missing_expiry:
        score -= 3.5
    return round(max(0.0, min(10.0, score)), 2)


# ── Ingredient & preservative scores ─────────────────────────────────────────

def ingredient_risk_score(
    ingredient_count: int,
    high_risk_flag: bool,
    has_preservatives: bool,
) -> float:
    """
    Higher ingredient count and presence of high-risk ingredients increase risk.
    Preservatives slightly reduce it.
    """
    base = min(10.0, ingredient_count * 0.3)
    if high_risk_flag:
        base = min(10.0, base + 3.0)
    if has_preservatives:
        base = max(0.0, base - 1.5)
    return round(base, 2)


def preservative_effect_score(preservative_count: int) -> float:
    return round(min(10.0, preservative_count * 2.0), 2)


# ── Final composite risk ──────────────────────────────────────────────────────

def final_risk_score(
    storage_risk: float,
    packaging_risk: float,
    ingredient_risk: float,
    condition_penalty: float,
    opened_penalty: float,
    freshness: float,
    q10_factor: float,
) -> float:
    """
    Weighted composite risk score.  Range 0–10.

    Weights chosen to reflect relative importance for shelf-life:
        storage      : 30 %
        packaging    : 15 %
        ingredient   : 10 %
        condition    : 20 %
        opened       : 10 %
        freshness    : 10 %  (inverted – high freshness → low risk)
        q10 factor   : 5 %
    """
    freshness_risk = max(0.0, 10.0 - freshness)
    q10_risk = min(10.0, (q10_factor - 1.0) * 3.0) if q10_factor > 1 else 0.0

    score = (
        storage_risk    * 0.30
        + packaging_risk  * 0.15
        + ingredient_risk * 0.10
        + condition_penalty * 0.20
        + opened_penalty  * 0.10
        + freshness_risk  * 0.10
        + q10_risk        * 0.05
    )
    return round(min(10.0, max(0.0, score)), 2)


# ── Target label derivation ───────────────────────────────────────────────────

def derive_target_decision(
    remaining_days: int,
    official_shelf_life: int,
    priority_sale_threshold_pct: float,
    rejection_threshold_pct: float,
) -> str:
    """
    ACCEPTED         : remaining_days > priority_sale_threshold days
    PRIORITY_SALE    : remaining_days in (rejection_threshold, priority_sale_threshold]
    REJECTED         : remaining_days <= rejection_threshold days
    """
    if official_shelf_life <= 0:
        return "REJECTED"
    priority_cutoff = int(official_shelf_life * priority_sale_threshold_pct)
    reject_cutoff   = int(official_shelf_life * rejection_threshold_pct)

    if remaining_days <= 0 or remaining_days <= reject_cutoff:
        return "REJECTED"
    elif remaining_days <= priority_cutoff:
        return "PRIORITY_SALE"
    else:
        return "ACCEPTED"


def derive_spoilage_risk_level(final_risk: float) -> str:
    if final_risk >= 8.0:
        return "CRITICAL"
    elif final_risk >= 6.0:
        return "HIGH"
    elif final_risk >= 3.5:
        return "MEDIUM"
    else:
        return "LOW"


def derive_manual_review_required(
    decision: str,
    has_low_ocr: bool,
    is_damaged: bool,
    final_risk: float,
) -> bool:
    return (
        decision == "REJECTED"
        or (decision == "PRIORITY_SALE" and (has_low_ocr or is_damaged))
        or final_risk >= 8.5
    )
