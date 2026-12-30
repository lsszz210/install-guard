"""Tests for ig.diff — lockfile diff and diff report."""

import json
import os
import unittest

from tests.helpers import EXAMPLES_DIR, TempProject

from ig import diff as diff_mod


def lock(packages: dict) -> str:
    return json.dumps({"name": "app", "lockfileVersion": 3, "packages": {"": {"name": "app"}, **packages}})


def entry(version="1.0.0", resolved="https://registry.npmjs.org/x/-/x-1.0.0.tgz", integrity="sha512-abc", **kw):
    return {"version": version, "resolved": resolved, "integrity": integrity, **kw}


class TestDiff(unittest.TestCase):
    def setUp(self):
        self.tmp = TempProject({})
        self.root = self.tmp.__enter__()

    def tearDown(self):
        self.tmp.__exit__(None, None, None)

    def write(self, name, text):
        path = os.path.join(self.root, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
        return path

    def test_no_changes_gives_clear(self):
        b = self.write("b.json", lock({"node_modules/a": entry()}))
        a = self.write("a.json", lock({"node_modules/a": entry()}))
        d = diff_mod.diff_lockfiles(b, a)
        self.assertEqual(d["added_count"], 0)
        self.assertEqual(d["verdict"], "CLEAR")

    def test_added_package_listed(self):
        b = self.write("b.json", lock({}))
        a = self.write("a.json", lock({"node_modules/axios": entry("1.7.0", "https://registry.npmjs.org/axios/-/axios-1.7.0.tgz")}))
        d = diff_mod.diff_lockfiles(b, a)
        self.assertEqual(d["added_count"], 1)
        self.assertEqual(d["added"][0]["name"], "axios")
        self.assertEqual(d["verdict"], "CLEAR")

    def test_added_with_install_script_is_flagged(self):
        b = self.write("b.json", lock({}))
        a = self.write("a.json", lock({"node_modules/sharp": entry(hasInstallScript=True)}))
        d = diff_mod.diff_lockfiles(b, a)
        self.assertEqual(d["added"][0]["has_install_script"], True)
        self.assertEqual(d["install_script_added"], ["sharp"])
        self.assertIn("LK-304", [f["rule_id"] for f in d["findings"]])

    def test_added_off_registry_is_high_review(self):
        b = self.write("b.json", lock({}))
        a = self.write("a.json", lock({"node_modules/evil": entry("1.0.0", "https://npm.example.com/evil/-/evil-1.0.0.tgz")}))
        d = diff_mod.diff_lockfiles(b, a)
        self.assertIn("LK-301", [f["rule_id"] for f in d["findings"]])
        self.assertEqual(d["verdict"], "REVIEW")

    def test_added_typosquat_is_lk308(self):
        b = self.write("b.json", lock({}))
        a = self.write("a.json", lock({"node_modules/lodahs": entry("4.17.12", "https://registry.npmjs.org/lodahs/-/lodahs-4.17.12.tgz")}))
        d = diff_mod.diff_lockfiles(b, a)
        self.assertIn("LK-308", [f["rule_id"] for f in d["findings"]])

    def test_removed_package_listed(self):
        b = self.write("b.json", lock({"node_modules/old": entry()}))
        a = self.write("a.json", lock({}))
        d = diff_mod.diff_lockfiles(b, a)
        self.assertEqual(d["removed_count"], 1)
        self.assertEqual(d["removed"][0]["name"], "old")

    def test_changed_version_detected(self):
        b = self.write("b.json", lock({"node_modules/a": entry("1.0.0")}))
        a = self.write("a.json", lock({"node_modules/a": entry("1.0.1")}))
        d = diff_mod.diff_lockfiles(b, a)
        self.assertEqual(d["changed_count"], 1)
        self.assertEqual(d["changed"][0]["before"], ["1.0.0"])
        self.assertEqual(d["changed"][0]["after"], ["1.0.1"])

    def test_existing_finding_not_reported_again(self):
        # evil was already there before; diff only looks at added entries.
        evil = entry("1.0.0", "https://npm.example.com/evil/-/evil-1.0.0.tgz")
        b = self.write("b.json", lock({"node_modules/evil": evil}))
        a = self.write("a.json", lock({"node_modules/evil": evil, "node_modules/axios": entry()}))
        d = diff_mod.diff_lockfiles(b, a)
        self.assertEqual(d["findings"], [])

    def test_invalid_before_raises(self):
        b = self.write("b.json", "{nope")
        a = self.write("a.json", lock({}))
        with self.assertRaises(ValueError):
            diff_mod.diff_lockfiles(b, a)

    def test_not_a_lockfile_raises(self):
        b = self.write("b.json", '{"hello": 1}')
        a = self.write("a.json", lock({}))
        with self.assertRaises(ValueError):
            diff_mod.diff_lockfiles(b, a)

    def test_render_text_contains_counts(self):
        b = self.write("b.json", lock({}))
        a = self.write("a.json", lock({"node_modules/axios": entry()}))
        d = diff_mod.diff_lockfiles(b, a)
        text = diff_mod.render_text(d)
        self.assertIn("Added 1", text)
        self.assertIn("axios", text)

    def test_render_markdown_contains_table(self):
        d = diff_mod.diff_lockfiles(
            os.path.join(EXAMPLES_DIR, "lock-before.json"), os.path.join(EXAMPLES_DIR, "lock-after.json")
        )
        md = diff_mod.render_markdown(d)
        self.assertIn("# Install Safety Diff Report", md)
        self.assertIn("| Package | Version | Install script | Resolved host |", md)
        self.assertIn("lodahs", md)

    def test_examples_diff_counts(self):
        d = diff_mod.diff_lockfiles(
            os.path.join(EXAMPLES_DIR, "lock-before.json"), os.path.join(EXAMPLES_DIR, "lock-after.json")
        )
        self.assertEqual(d["added_count"], 2)
        self.assertEqual(d["verdict"], "REVIEW")
        rule_ids = sorted(f["rule_id"] for f in d["findings"])
        self.assertEqual(rule_ids, ["LK-301", "LK-304", "LK-308"])


if __name__ == "__main__":
    unittest.main()
