import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from signguard.scene import generate, SIGN_TYPES, DEFECT_LABELS
from signguard.scoring import visibility, band
from signguard.defects import classify, severity, benchmark
from signguard.triage import risk, crew_hours, greedy_select, exact_select, route_order
from signguard.pipeline import run


def fresh_sign(**obs):
    s = copy.deepcopy(generate(1)[0])
    s.distance_m = 20.0
    s.obs.update({"tilt_deg": 0.0, "contrast": 0.95, "occlusion_pct": 0.0,
                  "graffiti_pct": 0.0, "reflectivity": 0.95, "distance_m": 20.0})
    s.obs.update(obs)
    return s


class SceneTests(unittest.TestCase):
    def test_deterministic_seed(self):
        a, b = generate(30), generate(30)
        self.assertEqual([s.sign_id for s in a], [s.sign_id for s in b])
        self.assertEqual([s.contrast for s in a], [s.contrast for s in b])

    def test_count_and_sorted_by_km(self):
        signs = generate(240)
        self.assertEqual(len(signs), 240)
        kms = [s.km_marker for s in signs]
        self.assertEqual(kms, sorted(kms))

    def test_km_within_corridor(self):
        self.assertTrue(all(0 <= s.km_marker <= 60 for s in generate(240)))

    def test_sign_types_known(self):
        self.assertTrue(all(s.sign_type in SIGN_TYPES for s in generate(240)))

    def test_criticality_range(self):
        self.assertTrue(all(1 <= s.criticality <= 5 for s in generate(240)))

    def test_stop_more_critical_than_info(self):
        self.assertGreater(SIGN_TYPES["stop"][2], SIGN_TYPES["direction_info"][2])
        self.assertGreater(SIGN_TYPES["school_crossing"][2],
                           SIGN_TYPES["tourist_info"][2])

    def test_attribute_ranges(self):
        for s in generate(240):
            self.assertTrue(0 <= s.contrast <= 1)
            self.assertTrue(0 <= s.occlusion_pct <= 100)
            self.assertTrue(0 <= s.reflectivity <= 1)
            self.assertTrue(s.traffic_vph > 0)

    def test_observed_present(self):
        for s in generate(20):
            for k in ("tilt_deg", "contrast", "occlusion_pct",
                      "graffiti_pct", "reflectivity", "distance_m"):
                self.assertIn(k, s.obs)

    def test_true_defects_subset_of_labels(self):
        for s in generate(240):
            self.assertTrue(set(s.true_defects()) <= set(DEFECT_LABELS))


class ScoringTests(unittest.TestCase):
    def test_pristine_sign_scores_high(self):
        v = visibility(fresh_sign())
        self.assertFalse(v["abstain"])
        self.assertGreater(v["score"], 85)

    def test_faded_sign_scores_lower(self):
        self.assertLess(visibility(fresh_sign(contrast=0.25))["score"],
                        visibility(fresh_sign())["score"])

    def test_occlusion_lowers_score(self):
        self.assertLess(visibility(fresh_sign(occlusion_pct=60))["score"],
                        visibility(fresh_sign())["score"])

    def test_tilt_lowers_score(self):
        self.assertLess(visibility(fresh_sign(tilt_deg=30))["score"],
                        visibility(fresh_sign())["score"])

    def test_low_reflectivity_lowers_score(self):
        self.assertLess(visibility(fresh_sign(reflectivity=0.1))["score"],
                        visibility(fresh_sign())["score"])

    def test_score_bounds(self):
        for s in generate(240):
            v = visibility(s)
            if v["score"] is not None:
                self.assertTrue(0 <= v["score"] <= 100)

    def test_abstain_when_too_small(self):
        s = fresh_sign()
        s.distance_m = 200.0
        v = visibility(s)
        self.assertTrue(v["abstain"])
        self.assertIsNone(v["score"])

    def test_abstain_when_heavily_occluded(self):
        v = visibility(fresh_sign(occlusion_pct=90))
        self.assertTrue(v["abstain"])
        self.assertIn("occluded", v["reason"])

    def test_uncertainty_range(self):
        for s in generate(240):
            self.assertTrue(0 <= visibility(s)["uncertainty"] <= 1)

    def test_bands(self):
        self.assertEqual(band(90), "good")
        self.assertEqual(band(60), "watch")
        self.assertEqual(band(40), "poor")
        self.assertEqual(band(10), "critical")
        self.assertEqual(band(None), "recheck")


class DefectTests(unittest.TestCase):
    def test_pristine_is_ok(self):
        self.assertEqual(classify(fresh_sign()), [])

    def test_each_label_detectable(self):
        self.assertIn("faded", classify(fresh_sign(contrast=0.2)))
        self.assertIn("occluded", classify(fresh_sign(occlusion_pct=60)))
        self.assertIn("tilted", classify(fresh_sign(tilt_deg=-20)))
        self.assertIn("damaged", classify(fresh_sign(graffiti_pct=60)))
        self.assertIn("missing_reflectivity",
                      classify(fresh_sign(reflectivity=0.1)))

    def test_multi_label(self):
        labels = classify(fresh_sign(contrast=0.2, occlusion_pct=60,
                                     tilt_deg=20))
        self.assertEqual(set(labels), {"faded", "occluded", "tilted"})

    def test_severity_zero_for_ok(self):
        self.assertEqual(severity([]), 0.0)

    def test_severity_grows_with_more_defects(self):
        self.assertGreater(severity(["occluded", "faded"]),
                           severity(["occluded"]))

    def test_benchmark_shape(self):
        signs = generate(240)
        abst = {s.sign_id for s in signs if visibility(s)["abstain"]}
        b = benchmark(signs, abst)
        self.assertEqual(set(b["per_label"]), set(DEFECT_LABELS))
        self.assertTrue(0 < b["micro_f1"] < 1)  # honest, not fake-perfect
        self.assertEqual(b["scored_signs"] + b["abstained"], 240)

    def test_benchmark_coverage(self):
        signs = generate(240)
        abst = {s.sign_id for s in signs if visibility(s)["abstain"]}
        b = benchmark(signs, abst)
        self.assertAlmostEqual(b["coverage_pct"],
                               round(100 * b["scored_signs"] / 240, 1))


class TriageTests(unittest.TestCase):
    def test_no_defect_no_risk(self):
        self.assertEqual(risk(fresh_sign(), [], 90), 0.0)

    def test_critical_sign_riskier_than_info(self):
        stop = fresh_sign(); stop.criticality = 5
        info = fresh_sign(); info.criticality = 1
        self.assertGreater(risk(stop, ["occluded"], 40),
                           risk(info, ["occluded"], 40))

    def test_more_traffic_more_risk(self):
        busy = fresh_sign(); busy.traffic_vph = 3000
        quiet = fresh_sign(); quiet.traffic_vph = 50
        self.assertGreater(risk(busy, ["faded"], 50),
                           risk(quiet, ["faded"], 50))

    def test_crew_hours_positive_and_grows(self):
        self.assertEqual(crew_hours([]), 0.0)
        self.assertGreater(crew_hours(["damaged", "faded"]),
                           crew_hours(["damaged"]))

    def _items(self):
        return [{"sign_id": f"S{i}", "risk": r, "crew_hours": h,
                 "km_marker": float(i)}
                for i, (r, h) in enumerate(
                    [(50, 2.0), (40, 1.0), (30, 3.0), (90, 4.0), (10, 0.5)])]

    def test_greedy_respects_budget(self):
        chosen, used = greedy_select(self._items(), 5.0)
        self.assertLessEqual(used, 5.0)

    def test_exact_at_least_greedy(self):
        items = self._items()
        g, _ = greedy_select(items, 5.0)
        e, used = exact_select(items, 5.0)
        self.assertLessEqual(used, 5.0 + 1e-9)
        self.assertGreaterEqual(sum(x["risk"] for x in e),
                                sum(x["risk"] for x in g))

    def test_exact_optimal_small(self):
        items = self._items()
        e, _ = exact_select(items, 5.0)
        # best combo within 5h: 90(4h)+40(1h)=130
        self.assertEqual(sum(x["risk"] for x in e), 130)

    def test_route_order_by_km(self):
        items = self._items()[::-1]
        kms = [x["km_marker"] for x in route_order(items)]
        self.assertEqual(kms, sorted(kms))


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.signs, cls.rows, cls.r = run()

    def test_bands_sum_to_total(self):
        self.assertEqual(sum(self.r["bands"].values()), 240)

    def test_exact_within_budget(self):
        self.assertLessEqual(self.r["exact"]["hours"], 40.0 + 1e-9)

    def test_greedy_gap_non_negative(self):
        self.assertGreaterEqual(self.r["greedy_gap_pct"], 0)

    def test_route_is_km_sorted(self):
        kms = [s["km_marker"] for s in self.r["crew_route"]]
        self.assertEqual(kms, sorted(kms))

    def test_top_risk_is_stop_or_school_or_speed(self):
        self.assertIn(self.r["top_risks"][0]["sign_type"],
                      ("stop", "school_crossing", "speed_limit", "yield",
                       "no_entry"))

    def test_synthetic_flag(self):
        self.assertTrue(self.r["synthetic"])
        self.assertEqual(self.r["seed"], 20261231)


if __name__ == "__main__":
    unittest.main()
