import unittest

from scripts.ringkasan_pengujian import (
    analyze_by_distance, evaluate_criteria, summarize,
)


def row(**overrides):
    data = {
        "target": "",
        "status_depth": "tidak_valid",
        "error_z_cm": "",
        "jarak_aktual_z_cm": "",
        "posisi": "",
        "tinggi": "",
        "pointing_error_cm": "",
        "kena_target": "",
    }
    data.update(overrides)
    return data


class SummarizeTests(unittest.TestCase):
    def test_counts_means_and_success_rate(self):
        rows = [
            row(status_depth="valid", error_z_cm="2", kena_target="ya",
                pointing_error_cm="1"),
            row(status_depth="valid", error_z_cm="4", kena_target="tidak",
                pointing_error_cm="3"),
            # Error pada depth tidak valid tidak ikut rata-rata error,
            # tetapi pointing error tetap dicatat.
            row(error_z_cm="100", pointing_error_cm="5"),
            row(status_depth="valid", kena_target="ya"),
        ]
        result = summarize(rows)
        self.assertEqual(result["total"], 4)
        self.assertEqual(result["depth_valid"], 3)
        self.assertEqual(result["depth_invalid"], 1)
        self.assertEqual(result["error_count"], 2)
        self.assertEqual(result["error_mean_cm"], 3.0)
        self.assertEqual(result["pointing_error_count"], 3)
        self.assertEqual(result["pointing_error_mean_cm"], 3.0)
        self.assertEqual(result["pointing_count"], 3)
        self.assertEqual(result["success_count"], 2)
        self.assertEqual(result["pointing_unrecorded"], 1)
        self.assertAlmostEqual(result["success_rate_pct"], 200.0 / 3)

    def test_empty_rows(self):
        result = summarize([])
        self.assertEqual(result["total"], 0)
        self.assertIsNone(result["error_mean_cm"])
        self.assertIsNone(result["pointing_error_mean_cm"])
        self.assertIsNone(result["success_rate_pct"])


class EvaluateCriteriaTests(unittest.TestCase):
    def test_three_targets_and_80_percent_pass(self):
        rows = ([row(target=name, kena_target="ya")
                 for name in ("RED", "GREEN", "BLUE", "RED")]
                + [row(target="BLUE", kena_target="tidak")])
        result = evaluate_criteria(rows)
        self.assertEqual(result["targets"], ["BLUE", "GREEN", "RED"])
        self.assertEqual(result["target_count"], 3)
        self.assertTrue(result["targets_ok"])
        self.assertEqual(result["success_rate_pct"], 80.0)
        self.assertTrue(result["success_ok"])

    def test_fewer_than_three_targets_or_below_80_percent_fail(self):
        rows = [row(target="RED", kena_target="ya")] * 3 + [
            row(target="GREEN", kena_target="tidak")]
        result = evaluate_criteria(rows)
        self.assertFalse(result["targets_ok"])
        self.assertFalse(result["success_ok"])

    def test_unrecorded_target_and_pointing_never_pass(self):
        result = evaluate_criteria([row(), row(kena_target="ya")])
        self.assertEqual(result["target_count"], 0)
        self.assertFalse(result["targets_ok"])


class AnalyzeByDistanceTests(unittest.TestCase):
    def test_groups_by_actual_distance_in_numeric_order(self):
        rows = [
            row(jarak_aktual_z_cm="100", status_depth="valid",
                error_z_cm="10", kena_target="tidak"),
            row(jarak_aktual_z_cm="50", status_depth="valid",
                error_z_cm="1", kena_target="ya", pointing_error_cm="0.5"),
            row(jarak_aktual_z_cm="50", status_depth="valid",
                error_z_cm="3", kena_target="ya", pointing_error_cm="1.5"),
            row(kena_target="ya"),
        ]
        result = analyze_by_distance(rows)
        self.assertEqual(
            list(result), ["50", "100", "(jarak tidak dicatat)"])
        self.assertEqual(result["50"]["error_mean_cm"], 2.0)
        self.assertEqual(result["50"]["pointing_error_mean_cm"], 1.0)
        self.assertEqual(result["50"]["success_rate_pct"], 100.0)
        self.assertEqual(result["100"]["success_rate_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
