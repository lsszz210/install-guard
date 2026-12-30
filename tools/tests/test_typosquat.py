"""Tests for ig.typosquat — name normalization, edit distance, classification."""

import unittest

from tests.helpers import TOOLS_DIR  # noqa: F401  (adds tools/ to sys.path)

from ig import data, typosquat


class TestNormalize(unittest.TestCase):
    def test_pypi_lowercase(self):
        self.assertEqual(typosquat.normalize_pypi("Requests"), "requests")

    def test_pypi_underscore_to_hyphen(self):
        self.assertEqual(typosquat.normalize_pypi("python_dateutil"), "python-dateutil")

    def test_pypi_dot_to_hyphen(self):
        self.assertEqual(typosquat.normalize_pypi("zope.interface"), "zope-interface")

    def test_pypi_double_separators_collapse(self):
        self.assertEqual(typosquat.normalize_pypi("a__b..c--d"), "a-b-c-d")


class TestDistance(unittest.TestCase):
    def test_equal(self):
        self.assertEqual(typosquat.damerau_levenshtein("lodash", "lodash"), 0)

    def test_substitution(self):
        self.assertEqual(typosquat.damerau_levenshtein("reqeusts", "requests"), 1)

    def test_insertion(self):
        self.assertEqual(typosquat.damerau_levenshtein("loadsh", "lodash"), 1)

    def test_deletion(self):
        self.assertEqual(typosquat.damerau_levenshtein("lodsh", "lodash"), 1)

    def test_adjacent_transposition_costs_one(self):
        self.assertEqual(typosquat.damerau_levenshtein("lodahs", "lodash"), 1)

    def test_two_edits(self):
        self.assertEqual(typosquat.damerau_levenshtein("lodxzh", "lodash"), 2)

    def test_empty_string(self):
        self.assertEqual(typosquat.damerau_levenshtein("", "abc"), 3)
        self.assertEqual(typosquat.damerau_levenshtein("abc", ""), 3)

    def test_far_apart(self):
        self.assertEqual(typosquat.damerau_levenshtein("express", "lodash"), 6)


class TestNpmClassification(unittest.TestCase):
    def test_exact_top_name_is_clean(self):
        self.assertEqual(typosquat.classify("lodash", "npm"), [])
        self.assertEqual(typosquat.classify("react", "npm"), [])
        self.assertEqual(typosquat.classify("express", "npm"), [])

    def test_exact_name_case_insensitive(self):
        self.assertEqual(typosquat.classify("Lodash", "npm"), [])

    def test_transposition_typo(self):
        hits = typosquat.classify("lodahs", "npm")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["kind"], "typo1")
        self.assertEqual(hits[0]["target"], "lodash")

    def test_substitution_typo(self):
        hits = typosquat.classify("axois", "npm")
        self.assertTrue(any(h["target"] == "axios" and h["kind"] == "typo1" for h in hits))

    def test_missing_letter_typo(self):
        hits = typosquat.classify("expres", "npm")
        self.assertEqual(hits[0]["kind"], "typo1")
        self.assertEqual(hits[0]["target"], "express")

    def test_short_names_not_compared(self):
        # 3-letter names are below the typo1 minimum length of 4.
        self.assertEqual(typosquat.classify("d3x", "npm"), [])

    def test_scoped_top_name_clean(self):
        self.assertEqual(typosquat.classify("@types/node", "npm"), [])
        self.assertEqual(typosquat.classify("@prisma/client", "npm"), [])

    def test_scoped_top_part_clean(self):
        # @types/lodash — the package part is an exact top name.
        self.assertEqual(typosquat.classify("@types/lodash", "npm"), [])

    def test_scoped_typo_detected(self):
        hits = typosquat.classify("@types/lodahs", "npm")
        self.assertEqual(hits[0]["kind"], "typo1")
        self.assertEqual(hits[0]["target"], "lodash")

    def test_combosquat_detected(self):
        hits = typosquat.classify("express-utils", "npm")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["kind"], "combosquat")
        self.assertEqual(hits[0]["target"], "express")

    def test_combosquat_not_on_random_suffix(self):
        self.assertEqual(typosquat.classify("express-validator", "npm"), [])

    def test_combosquat_ignores_real_family_package(self):
        # lodash-es is a real top package: exact match, no combosquat.
        self.assertEqual(typosquat.classify("lodash-es", "npm"), [])

    def test_two_edit_near_miss_long_name(self):
        hits = typosquat.classify("nod-fetchy", "npm")
        self.assertEqual(hits[0]["kind"], "typo2")
        self.assertEqual(hits[0]["target"], "node-fetch")

    def test_two_edit_requires_length(self):
        # short names cannot be typo2
        hits = typosquat.classify("loashx", "npm")
        self.assertTrue(all(h["kind"] != "typo2" for h in hits))

    def test_unrelated_name_clean(self):
        self.assertEqual(typosquat.classify("my-internal-tools", "npm"), [])

    def test_unknown_ecosystem_raises(self):
        with self.assertRaises(ValueError):
            typosquat.classify("lodash", "cargo")


class TestPypiClassification(unittest.TestCase):
    def test_exact_pypi_clean(self):
        self.assertEqual(typosquat.classify("requests", "pypi"), [])
        self.assertEqual(typosquat.classify("python-dateutil", "pypi"), [])

    def test_typo_transposition(self):
        hits = typosquat.classify("reqeusts", "pypi")
        self.assertEqual(hits[0]["kind"], "typo1")
        self.assertEqual(hits[0]["target"], "requests")

    def test_separator_variant(self):
        hits = typosquat.classify("python_dateutil", "pypi")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]["kind"], "sep_variant")
        self.assertEqual(hits[0]["target"], "python-dateutil")

    def test_dot_separator_variant(self):
        hits = typosquat.classify("python.dateutil", "pypi")
        self.assertEqual(hits[0]["kind"], "sep_variant")

    def test_uppercase_exact_is_clean(self):
        self.assertEqual(typosquat.classify("Requests", "pypi"), [])

    def test_combosquat_pypi(self):
        hits = typosquat.classify("requests-utils", "pypi")
        self.assertEqual(hits[0]["kind"], "combosquat")
        self.assertEqual(hits[0]["target"], "requests")

    def test_typo1_near_pypi_top(self):
        hits = typosquat.classify("beautifulsuop4", "pypi")
        self.assertEqual(hits[0]["kind"], "typo1")

    def test_unrelated_pypi_clean(self):
        self.assertEqual(typosquat.classify("my-internal-sdk", "pypi"), [])

    def test_describe_typo(self):
        self.assertIn("1 edit", typosquat.describe({"kind": "typo1", "target": "lodash", "distance": 1}))

    def test_describe_sep(self):
        self.assertIn("separator variant", typosquat.describe({"kind": "sep_variant", "target": "x", "distance": 0}))

    def test_describe_combosquat(self):
        self.assertIn("combosquat", typosquat.describe({"kind": "combosquat", "target": "express", "distance": 0}))

    def test_top_lists_are_lowercase_and_unique(self):
        self.assertEqual(len([n for n in data.TOP_NPM if n != n.lower()]), 0)
        self.assertEqual(len(set(data.TOP_NPM)), len(data.TOP_NPM))
        self.assertEqual(len(set(data.TOP_PYPI)), len(data.TOP_PYPI))


if __name__ == "__main__":
    unittest.main()
