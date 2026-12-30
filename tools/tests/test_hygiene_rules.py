"""Tests for ig.hygiene_rules — HY-501..HY-508."""

import unittest

from tests.helpers import TOOLS_DIR, ids  # noqa: F401

from ig import hygiene_rules

SHA = "a" * 40

WF_CLEAN = f"""
name: ci
on: push
permissions:
  contents: read
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@{SHA}
      - run: npm ci --ignore-scripts
"""


def wf(text):
    return hygiene_rules.check_workflow(".github/workflows/ci.yml", text)


class TestUsesPins(unittest.TestCase):
    def test_sha_pin_clean(self):
        self.assertEqual(wf(WF_CLEAN), [])

    def test_tag_pin_is_hy501(self):
        fs = wf("steps:\n  - uses: actions/checkout@v4\n")
        d = {f.rule_id: f for f in fs}
        self.assertIn("HY-501", d)
        self.assertEqual(d["HY-501"].severity, "low")

    def test_branch_pin_is_hy502(self):
        fs = wf("steps:\n  - uses: actions/checkout@main\n")
        d = {f.rule_id: f for f in fs}
        self.assertIn("HY-502", d)
        self.assertEqual(d["HY-502"].severity, "medium")

    def test_latest_pin_is_hy502(self):
        self.assertIn("HY-502", ids(wf("steps:\n  - uses: some/action@latest\n")))

    def test_missing_ref_is_hy502(self):
        self.assertIn("HY-502", ids(wf("steps:\n  - uses: some/action\n")))

    def test_local_action_skipped(self):
        self.assertEqual(wf("steps:\n  - uses: ./.github/actions/local\n"), [])

    def test_docker_action_skipped(self):
        self.assertEqual(wf("steps:\n  - uses: docker://alpine:3\n"), [])

    def test_quoted_uses_supported(self):
        fs = wf('steps:\n  - uses: "actions/setup-node@v4"\n')
        self.assertIn("HY-501", ids(fs))


class TestPrivilegedTrigger(unittest.TestCase):
    def test_pull_request_target_with_head_ref_is_hy503(self):
        text = "on: pull_request_target\nsteps:\n  - uses: actions/checkout@v4\n    with:\n      ref: ${{ github.event.pull_request.head.sha }}\n"
        fs = wf(text)
        self.assertIn("HY-503", ids(fs))

    def test_workflow_run_with_head_ref_is_hy503(self):
        text = "on:\n  workflow_run:\n    workflows: [ci]\nsteps:\n  - run: echo ${{ github.head_ref }}\n"
        self.assertIn("HY-503", ids(wf(text)))

    def test_pull_request_target_without_head_is_not_hy503(self):
        text = "on: pull_request_target\nsteps:\n  - uses: actions/checkout@v4\n"
        self.assertNotIn("HY-503", ids(wf(text)))

    def test_plain_pull_request_not_hy503(self):
        text = "on: pull_request\nsteps:\n  - run: echo ${{ github.head_ref }}\n"
        self.assertNotIn("HY-503", ids(wf(text)))


class TestOtherWorkflowRules(unittest.TestCase):
    def test_write_all_is_hy504(self):
        fs = wf("permissions: write-all\n")
        d = {f.rule_id: f for f in fs}
        self.assertIn("HY-504", d)
        self.assertEqual(d["HY-504"].severity, "medium")

    def test_curl_pipe_bash_is_hy505(self):
        fs = wf("steps:\n  - run: curl -fsSL https://example.com/install.sh | bash\n")
        self.assertIn("HY-505", ids(fs))

    def test_wget_pipe_sh_is_hy505(self):
        fs = wf("steps:\n  - run: wget -qO- https://example.com/i.sh | sh\n")
        self.assertIn("HY-505", ids(fs))

    def test_powershell_iex_is_hy505(self):
        fs = wf("steps:\n  - run: iwr https://example.com/i.ps1 | iex\n")
        self.assertIn("HY-505", ids(fs))

    def test_npm_install_is_hy506(self):
        fs = wf("steps:\n  - run: npm install\n")
        self.assertIn("HY-506", ids(fs))

    def test_npm_ci_is_clean(self):
        self.assertNotIn("HY-506", ids(wf("steps:\n  - run: npm ci\n")))

    def test_npm_install_ignore_scripts_is_clean(self):
        self.assertNotIn("HY-506", ids(wf("steps:\n  - run: npm install --ignore-scripts\n")))

    def test_npm_install_global_is_clean(self):
        self.assertNotIn("HY-506", ids(wf("steps:\n  - run: npm install -g wrangler\n")))

    def test_clean_workflow_no_findings(self):
        self.assertEqual(wf(WF_CLEAN), [])


class TestEngines(unittest.TestCase):
    def test_missing_engines_npm_is_hy507(self):
        fs = hygiene_rules.check_engines_npm("package.json", {"engines": {"node": ">=20"}})
        self.assertEqual(ids(fs), ["HY-507"])

    def test_engines_npm_below_12(self):
        fs = hygiene_rules.check_engines_npm("package.json", {"engines": {"npm": ">=10"}})
        self.assertEqual(ids(fs), ["HY-507"])

    def test_engines_npm_12_ok(self):
        self.assertEqual(hygiene_rules.check_engines_npm("package.json", {"engines": {"npm": ">=12"}}), [])

    def test_engines_npm_13_ok(self):
        self.assertEqual(hygiene_rules.check_engines_npm("package.json", {"engines": {"npm": "13.x"}}), [])

    def test_no_engines_object(self):
        fs = hygiene_rules.check_engines_npm("package.json", {})
        self.assertEqual(ids(fs), ["HY-507"])


class TestNoNpmrc(unittest.TestCase):
    def test_advice_is_info(self):
        fs = hygiene_rules.advice_no_npmrc()
        self.assertEqual(ids(fs), ["HY-508"])
        self.assertEqual(fs[0].severity, "info")


if __name__ == "__main__":
    unittest.main()
