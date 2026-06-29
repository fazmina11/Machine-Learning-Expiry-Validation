"""
test_formulas.py
Unit tests for utils/formulas.py — runs without any DB connection.

Run with:
    python -m pytest tests/test_formulas.py -v
    # or without pytest:
    python tests/test_formulas.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import unittest
from utils.formulas import (
    q10_spoilage_factor,
    q10_estimated_remaining_days,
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


class TestQ10(unittest.TestCase):

    def test_no_deviation_returns_1(self):
        factor = q10_spoilage_factor(4.0, 4.0, 3.0)
        self.assertAlmostEqual(factor, 1.0, places=3)

    def test_10_degree_rise_equals_q10(self):
        factor = q10_spoilage_factor(14.0, 4.0, 3.0)
        self.assertAlmostEqual(factor, 3.0, places=3)

    def test_negative_deviation_slows_spoilage(self):
        factor = q10_spoilage_factor(0.0, 4.0, 3.0)
        self.assertLess(factor, 1.0)

    def test_estimated_remaining_clamps_at_zero(self):
        result = q10_estimated_remaining_days(10, 100.0)
        self.assertEqual(result, 0)

    def test_estimated_remaining_no_change(self):
        result = q10_estimated_remaining_days(30, 1.0)
        self.assertEqual(result, 30)

    def test_estimated_remaining_halved(self):
        result = q10_estimated_remaining_days(30, 2.0)
        self.assertEqual(result, 15)


class TestRiskScores(unittest.TestCase):

    def test_temp_risk_zero_at_ideal(self):
        self.assertEqual(temperature_risk_score(4.0, 4.0), 0.0)

    def test_temp_risk_max_at_large_deviation(self):
        risk = temperature_risk_score(100.0, 4.0, tolerance=5.0)
        self.assertEqual(risk, 10.0)

    def test_humidity_risk_zero_at_ideal(self):
        self.assertEqual(humidity_risk_score(75.0, 75.0), 0.0)

    def test_storage_risk_weighted_correctly(self):
        sr = storage_risk_score(10.0, 0.0)
        self.assertAlmostEqual(sr, 6.0, places=1)


class TestFreshnessScore(unittest.TestCase):

    def test_full_fresh(self):
        self.assertEqual(freshness_score(0.0), 10.0)

    def test_half_consumed(self):
        self.assertEqual(freshness_score(0.5), 5.0)

    def test_fully_consumed_or_beyond(self):
        self.assertEqual(freshness_score(1.0), 0.0)
        self.assertEqual(freshness_score(1.5), 0.0)


class TestPenalties(unittest.TestCase):

    def test_condition_penalties(self):
        self.assertEqual(condition_penalty_score("EXCELLENT"), 0.0)
        self.assertEqual(condition_penalty_score("SPOILED"), 10.0)
        self.assertGreater(condition_penalty_score("DAMAGED"), condition_penalty_score("POOR"))

    def test_opened_penalty(self):
        self.assertEqual(opened_penalty_score(True), 4.0)
        self.assertEqual(opened_penalty_score(False), 0.0)


class TestDataQuality(unittest.TestCase):

    def test_perfect_ocr_no_missing(self):
        score = data_quality_score(1.0, False, False)
        self.assertEqual(score, 10.0)

    def test_missing_both_dates_reduces_score(self):
        score = data_quality_score(1.0, True, True)
        self.assertLess(score, 10.0)

    def test_score_clamped_to_zero(self):
        score = data_quality_score(0.0, True, True)
        self.assertEqual(score, 0.0)


class TestIngredientScores(unittest.TestCase):

    def test_preservative_effect_linear(self):
        self.assertEqual(preservative_effect_score(0), 0.0)
        self.assertEqual(preservative_effect_score(5), 10.0)

    def test_ingredient_risk_increases_with_count(self):
        low = ingredient_risk_score(3, False, False)
        high = ingredient_risk_score(20, True, False)
        self.assertGreater(high, low)


class TestTargetDerivation(unittest.TestCase):

    def test_accepted_when_plenty_remaining(self):
        d = derive_target_decision(100, 120, 0.20, 0.05)
        self.assertEqual(d, "ACCEPTED")

    def test_priority_sale_in_threshold_window(self):
        # 20 days left, shelf life 120, priority at 24, reject at 6
        d = derive_target_decision(20, 120, 0.20, 0.05)
        self.assertEqual(d, "PRIORITY_SALE")

    def test_rejected_when_expired(self):
        d = derive_target_decision(0, 30, 0.20, 0.05)
        self.assertEqual(d, "REJECTED")

    def test_rejected_below_reject_threshold(self):
        d = derive_target_decision(1, 120, 0.20, 0.05)
        self.assertEqual(d, "REJECTED")

    def test_spoilage_risk_levels(self):
        self.assertEqual(derive_spoilage_risk_level(9.0), "CRITICAL")
        self.assertEqual(derive_spoilage_risk_level(7.0), "HIGH")
        self.assertEqual(derive_spoilage_risk_level(4.5), "MEDIUM")
        self.assertEqual(derive_spoilage_risk_level(1.0), "LOW")

    def test_manual_review_true_for_rejected(self):
        self.assertTrue(
            derive_manual_review_required("REJECTED", False, False, 5.0)
        )

    def test_manual_review_false_for_accepted_clean(self):
        self.assertFalse(
            derive_manual_review_required("ACCEPTED", False, False, 2.0)
        )


class TestRowBuilderImport(unittest.TestCase):
    """Smoke test: imports and builds one row without crashing."""

    def test_build_row_smoke(self):
        import random
        from generators.row_builder import build_row

        rng = random.Random(0)
        row = build_row(rng, "v_test", "RULE_BASED")

        # Key presence checks
        for key in (
            "id", "category", "target_remaining_days", "target_decision",
            "final_risk_score", "q10_spoilage_factor", "freshness_score",
        ):
            self.assertIn(key, row, f"Missing key: {key}")

        # Target decision must be valid
        self.assertIn(row["target_decision"], ["ACCEPTED", "PRIORITY_SALE", "REJECTED"])

        # Remaining days must be non-negative
        self.assertGreaterEqual(row["target_remaining_days"], 0)

        # Risk score must be in range
        self.assertGreaterEqual(row["final_risk_score"], 0.0)
        self.assertLessEqual(row["final_risk_score"], 10.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
