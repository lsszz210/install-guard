"""Tests for ig.cli — subcommands, exit codes, output formats."""

import json
import os
import tempfile
import unittest

from tests.helpers import EXAMPLES_DIR, TempProject, run_cli


class TestRulesCommand(unittest.TestCase):
    def test_rules_text_lists_all_ids(self):
        code, out, _ = run_cli(["rules"])
        self.assertEqual(code, 0)
        self.assertIn("NM-101", out)
        self.assertIn("HY-508", out)
        self.assertEqual(out.count("  [") >= 48, True)

    def test_rules_json_count(self):
        code, out, _ = run_cli(["rules", "--format", "json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["rule_count"], 48)
        self.assertEqual(len(payload["rules"]), 48)
        self.assertEqual({r["family"] for r in payload["rules"]}, {"NM", "NC", "LK", "PY", "HY"})


class TestScanCommand(unittest.TestCase):
    def test_scan_risky_exit_1_on_high(self):
        code, out, _ = run_cli(["scan", "--path", os.path.join(EXAMPLES_DIR, "risky-npm")])
        self.assertEqual(code, 1)
        self.assertIn("Verdict: BLOCK", out)

    def test_scan_risky_never_exit_0(self):
        code, _, _ = run_cli(["scan", "--path", os.path.join(EXAMPLES_DIR, "risky-npm"), "--fail-on", "never"])
        self.assertEqual(code, 0)

    def test_scan_clean_exit_0(self):
        code, out, _ = run_cli(["scan", "--path", os.path.join(EXAMPLES_DIR, "clean-npm")])
        self.assertEqual(code, 0)
        self.assertIn("Verdict: CLEAR", out)
        self.assertIn("100/100", out)

    def test_scan_clean_fail_on_critical_exit_0(self):
        code, _, _ = run_cli(["scan", "--path", os.path.join(EXAMPLES_DIR, "clean-npm"), "--fail-on", "critical"])
        self.assertEqual(code, 0)

    def test_scan_json_payload(self):
        code, out, _ = run_cli(["scan", "--path", os.path.join(EXAMPLES_DIR, "clean-npm"), "--format", "json"])
        self.assertEqual(code, 0)
        payload = json.loads(out)
        self.assertEqual(payload["tool"], "install-guard")
        self.assertEqual(payload["verdict"], "CLEAR")
        self.assertEqual(payload["score"], 100)
        self.assertEqual(payload["counts"]["critical"], 0)
        self.assertEqual(payload["findings"], [])

    def test_scan_json_risky_finding_shape(self):
        code, out, _ = run_cli(["scan", "--path", os.path.join(EXAMPLES_DIR, "risky-npm"), "--format", "json"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["verdict"], "BLOCK")
        first = payload["findings"][0]
        self.assertEqual(set(first), {"rule_id", "severity", "file", "title", "message", "evidence", "fix"})
        self.assertEqual(first["severity"], "critical")

    def test_scan_md_writes_report(self):
        with tempfile.TemporaryDirectory() as d:
            out_path = os.path.join(d, "report.md")
            code, out, _ = run_cli(
                ["scan", "--path", os.path.join(EXAMPLES_DIR, "risky-npm"), "--format", "md", "--out", out_path]
            )
            self.assertEqual(code, 1)
            self.assertTrue(os.path.isfile(out_path))
            with open(out_path, encoding="utf-8") as fh:
                text = fh.read()
            self.assertIn("# Install Safety Report", text)
            self.assertIn("NM-102", text)
            self.assertIn("## Findings", text)
            self.assertIn("Install Safety Score", text)
            self.assertIn(f"Report written: {out_path}", out)

    def test_scan_md_default_filename(self):
        cwd = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            os.chdir(d)
            try:
                code, out, _ = run_cli(["scan", "--path", os.path.join(EXAMPLES_DIR, "clean-npm"), "--format", "md"])
                self.assertEqual(code, 0)
                self.assertTrue(os.path.isfile(os.path.join(d, "Install Safety Report.md")))
            finally:
                os.chdir(cwd)

    def test_scan_text_out_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            out_path = os.path.join(d, "scan.txt")
            code, _, _ = run_cli(["scan", "--path", os.path.join(EXAMPLES_DIR, "clean-npm"), "--out", out_path])
            self.assertEqual(code, 0)
            with open(out_path, encoding="utf-8") as fh:
                self.assertIn("Verdict: CLEAR", fh.read())

    def test_scan_missing_path_exit_2(self):
        code, _, err = run_cli(["scan", "--path", "/nonexistent/project/xyz"])
        self.assertEqual(code, 2)
        self.assertIn("not a directory", err)

    def test_scan_json_out_file(self):
        with tempfile.TemporaryDirectory() as d:
            out_path = os.path.join(d, "scan.json")
            code, out, _ = run_cli(
                ["scan", "--path", os.path.join(EXAMPLES_DIR, "clean-npm"), "--format", "json", "--out", out_path]
            )
            self.assertEqual(code, 0)
            with open(out_path, encoding="utf-8") as fh:
                payload = json.loads(fh.read())
            self.assertEqual(payload["verdict"], "CLEAR")

    def test_scan_without_npmrc_marks_info(self):
        with TempProject({"package.json": '{"engines": {"npm": ">=12"}}'}) as root:
            code, out, _ = run_cli(["scan", "--path", root])
            self.assertEqual(code, 0)
            self.assertIn("HY-508", out)
            self.assertIn("CLEAR", out)


class TestNamecheckCommand(unittest.TestCase):
    def test_lodahs_is_flag_exit_1(self):
        code, out, _ = run_cli(["namecheck", "--name", "lodahs"])
        self.assertEqual(code, 1)
        self.assertIn("NAME FLAG", out)
        self.assertIn("lodash", out)
        self.assertIn("--ignore-scripts", out)

    def test_lodash_is_clean_exit_0(self):
        code, out, _ = run_cli(["namecheck", "--name", "lodash"])
        self.assertEqual(code, 0)
        self.assertIn("NO NAME FLAG", out)

    def test_pypi_typo(self):
        code, out, _ = run_cli(["namecheck", "--name", "reqeusts", "--ecosystem", "pypi"])
        self.assertEqual(code, 1)
        self.assertIn("requests", out)

    def test_pypi_separator_variant(self):
        code, out, _ = run_cli(["namecheck", "--name", "python_dateutil", "--ecosystem", "pypi"])
        self.assertEqual(code, 1)
        self.assertIn("separator variant", out)

    def test_json_output(self):
        code, out, _ = run_cli(["namecheck", "--name", "express-utils", "--format", "json"])
        self.assertEqual(code, 1)
        payload = json.loads(out)
        self.assertEqual(payload["verdict"], "NAME FLAG")
        self.assertEqual(payload["flags"][0]["kind"], "combosquat")
        self.assertEqual(payload["flags"][0]["severity"], "medium")
        self.assertTrue(payload["recipe"])


class TestDiffCommand(unittest.TestCase):
    def test_diff_examples_review_exit_1(self):
        code, out, _ = run_cli(
            [
                "diff",
                "--before", os.path.join(EXAMPLES_DIR, "lock-before.json"),
                "--after", os.path.join(EXAMPLES_DIR, "lock-after.json"),
            ]
        )
        self.assertEqual(code, 1)
        self.assertIn("Verdict: REVIEW", out)
        self.assertIn("evil-pkg", out)
        self.assertIn("lodahs", out)

    def test_diff_never_exit_0(self):
        code, _, _ = run_cli(
            [
                "diff", "--fail-on", "never",
                "--before", os.path.join(EXAMPLES_DIR, "lock-before.json"),
                "--after", os.path.join(EXAMPLES_DIR, "lock-after.json"),
            ]
        )
        self.assertEqual(code, 0)

    def test_diff_json(self):
        code, out, _ = run_cli(
            [
                "diff", "--format", "json",
                "--before", os.path.join(EXAMPLES_DIR, "lock-before.json"),
                "--after", os.path.join(EXAMPLES_DIR, "lock-after.json"),
            ]
        )
        payload = json.loads(out)
        self.assertEqual(payload["added_count"], 2)
        self.assertEqual(payload["verdict"], "REVIEW")
        self.assertEqual(sorted(f["rule_id"] for f in payload["findings"]), ["LK-301", "LK-304", "LK-308"])

    def test_diff_md_out(self):
        with tempfile.TemporaryDirectory() as d:
            out_path = os.path.join(d, "diff.md")
            code, _, _ = run_cli(
                [
                    "diff", "--format", "md", "--out", out_path,
                    "--before", os.path.join(EXAMPLES_DIR, "lock-before.json"),
                    "--after", os.path.join(EXAMPLES_DIR, "lock-after.json"),
                ]
            )
            self.assertEqual(code, 1)
            with open(out_path, encoding="utf-8") as fh:
                self.assertIn("Install Safety Diff Report", fh.read())

    def test_diff_bad_lockfile_exit_2(self):
        with TempProject({"bad.json": "{nope", "ok.json": '{"packages": {}}'}) as root:
            code, _, err = run_cli(
                ["diff", "--before", os.path.join(root, "bad.json"), "--after", os.path.join(root, "ok.json")]
            )
            self.assertEqual(code, 2)
            self.assertIn("install-guard diff:", err)

    def test_diff_missing_file_exit_2(self):
        code, _, _ = run_cli(
            ["diff", "--before", "/nonexistent/a.json", "--after", os.path.join(EXAMPLES_DIR, "lock-after.json")]
        )
        self.assertEqual(code, 2)


class TestGeneralCli(unittest.TestCase):
    def test_version_flag(self):
        code, out, _ = run_cli(["--version"])
        self.assertEqual(code, 0)
        self.assertIn("install-guard 1.0.0", out)

    def test_no_command_exits_2(self):
        code, _, _ = run_cli([])
        self.assertEqual(code, 2)

    def test_unknown_command_exits_2(self):
        code, _, _ = run_cli(["frobnicate"])
        self.assertEqual(code, 2)

    def test_invalid_choice_exits_2(self):
        code, _, _ = run_cli(["scan", "--format", "xml"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
