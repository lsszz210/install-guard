"""Tests for ig.models — weights, score, verdict, sorting, fail-on."""

import unittest

from tests.helpers import TOOLS_DIR  # noqa: F401

from ig import models


def F(rule_id="X-1", severity="low", file="a", message="m"):
    return models.Finding(rule_id=rule_id, severity=severity, file=file, title="t", message=message)


class TestWeights(unittest.TestCase):
    def test_weights_table(self):
        self.assertEqual(models.SEVERITY_WEIGHTS["critical"], 30)
        self.assertEqual(models.SEVERITY_WEIGHTS["high"], 15)
        self.assertEqual(models.SEVERITY_WEIGHTS["medium"], 7)
        self.assertEqual(models.SEVERITY_WEIGHTS["low"], 2)
        self.assertEqual(models.SEVERITY_WEIGHTS["info"], 0)

    def test_empty_scan_is_100(self):
        self.assertEqual(models.score_for([]), 100)
        self.assertEqual(models.verdict_for([]), models.CLEAR)

    def test_score_subtracts_weights(self):
        fs = [F(severity="critical"), F(severity="high"), F(severity="medium"), F(severity="low"), F(severity="info")]
        self.assertEqual(models.score_for(fs), 100 - 30 - 15 - 7 - 2)

    def test_score_clamps_at_zero(self):
        self.assertEqual(models.score_for([F(severity="critical")] * 5), 0)

    def test_info_costs_nothing(self):
        self.assertEqual(models.score_for([F(severity="info")] * 3), 100)


class TestVerdict(unittest.TestCase):
    def test_critical_is_block(self):
        self.assertEqual(models.verdict_for([F(severity="critical")]), models.BLOCK)

    def test_two_highs_is_review_not_block(self):
        # 100 - 30 = 70 >= 60 → REVIEW
        self.assertEqual(models.verdict_for([F(severity="high"), F(severity="high")]), models.REVIEW)

    def test_score_below_60_is_block(self):
        fs = [F(severity="high")] * 3  # 100-45 = 55
        self.assertEqual(models.verdict_for(fs), models.BLOCK)

    def test_medium_is_review(self):
        self.assertEqual(models.verdict_for([F(severity="medium")]), models.REVIEW)

    def test_low_only_is_clear(self):
        self.assertEqual(models.verdict_for([F(severity="low")]), models.CLEAR)

    def test_info_only_is_clear(self):
        self.assertEqual(models.verdict_for([F(severity="info")]), models.CLEAR)

    def test_low_many_drops_below_90_to_review(self):
        # 6 lows = 12 → 88 < 90 → REVIEW even without high/medium
        self.assertEqual(models.verdict_for([F(severity="low")] * 6), models.REVIEW)

    def test_verdict_reason_block_critical(self):
        self.assertIn("BLOCK", models.verdict_reason([F(severity="critical")]))

    def test_verdict_reason_review(self):
        self.assertIn("REVIEW", models.verdict_reason([F(severity="high")]))

    def test_verdict_reason_clear(self):
        self.assertIn("CLEAR", models.verdict_reason([F(severity="low")]))


class TestSortingAndCounts(unittest.TestCase):
    def test_sort_worst_first(self):
        fs = [F(rule_id="B", severity="low"), F(rule_id="A", severity="critical"), F(rule_id="C", severity="high")]
        ordered = [f.rule_id for f in models.sort_findings(fs)]
        self.assertEqual(ordered, ["A", "C", "B"])

    def test_sort_by_rule_then_file(self):
        fs = [F(rule_id="B", file="z"), F(rule_id="A", file="b"), F(rule_id="A", file="a")]
        ordered = [(f.rule_id, f.file) for f in models.sort_findings(fs)]
        self.assertEqual(ordered, [("A", "a"), ("A", "b"), ("B", "z")])

    def test_count_by_severity(self):
        c = models.count_by_severity([F(severity="high"), F(severity="high"), F(severity="low"), F(severity="info")])
        self.assertEqual(c["high"], 2)
        self.assertEqual(c["low"], 1)
        self.assertEqual(c["info"], 1)
        self.assertEqual(c["critical"], 0)

    def test_clip_short_unchanged(self):
        self.assertEqual(models.clip("short line"), "short line")

    def test_clip_collapses_whitespace(self):
        self.assertEqual(models.clip("a\n  b\tc"), "a b c")

    def test_clip_adds_ellipsis(self):
        out = models.clip("x" * 200, limit=20)
        self.assertEqual(len(out), 20)
        self.assertTrue(out.endswith("…"))


class TestShouldFail(unittest.TestCase):
    def test_high_triggers_on_high(self):
        self.assertTrue(models.should_fail([F(severity="high")], "high"))

    def test_high_ignores_medium(self):
        self.assertFalse(models.should_fail([F(severity="medium")], "high"))

    def test_medium_triggers_on_medium(self):
        self.assertTrue(models.should_fail([F(severity="medium")], "medium"))

    def test_critical_only_on_critical(self):
        self.assertFalse(models.should_fail([F(severity="high")], "critical"))
        self.assertTrue(models.should_fail([F(severity="critical")], "critical"))

    def test_never_never_fails(self):
        self.assertFalse(models.should_fail([F(severity="critical")], "never"))

    def test_info_never_fails_even_asked(self):
        self.assertFalse(models.should_fail([F(severity="info")], "low"))

    def test_unknown_level_raises(self):
        with self.assertRaises(ValueError):
            models.should_fail([], "bogus")

    def test_finding_to_dict_keys(self):
        d = F().to_dict()
        self.assertEqual(set(d), {"rule_id", "severity", "file", "title", "message", "evidence", "fix"})


if __name__ == "__main__":
    unittest.main()
