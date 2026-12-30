"""Tests for ig.npmrc_rules — NC-201..NC-209 on .npmrc text."""

import unittest

from tests.helpers import TOOLS_DIR, ids  # noqa: F401

from ig import npmrc_rules

AUTH_KEY = "_authToken"
PASSWORD_KEY = "_password"


def check(text):
    return npmrc_rules.check_npmrc(".npmrc", text)


def literal_token_line():
    # Built at runtime so no credential-shaped literal sits in the test source.
    return "//registry.npmjs.org/:" + AUTH_KEY + "=" + ("a" * 24)


class TestParsing(unittest.TestCase):
    def test_parse_rows_skips_comments_and_blank(self):
        rows = npmrc_rules.parse_npmrc("# comment\n\nregistry=https://registry.npmjs.org/\n; also comment\nstrict-ssl=false\n")
        self.assertEqual([r[1] for r in rows], ["registry", "strict-ssl"])

    def test_parse_rows_line_numbers(self):
        rows = npmrc_rules.parse_npmrc("a=1\nb=2")
        self.assertEqual([r[0] for r in rows], [1, 2])

    def test_empty_file_gives_nc209_info_only(self):
        fs = check("")
        self.assertEqual(ids(fs), ["NC-209"])
        self.assertEqual(fs[0].severity, "info")


class TestAuthToken(unittest.TestCase):
    def test_literal_auth_token_is_critical(self):
        fs = check(literal_token_line())
        d = {f.rule_id: f for f in fs}
        self.assertIn("NC-201", d)
        self.assertEqual(d["NC-201"].severity, "critical")

    def test_literal_token_is_masked_in_evidence(self):
        fs = check(literal_token_line())
        ev = " ".join(e for f in fs for e in f.evidence)
        self.assertNotIn("a" * 24, ev)
        self.assertIn("****", ev)

    def test_env_placeholder_not_flagged(self):
        fs = check("//registry.npmjs.org/:_authToken=${NPM_TOKEN}")
        self.assertNotIn("NC-201", ids(fs))

    def test_dollar_placeholder_not_flagged(self):
        fs = check("//registry.npmjs.org/:_authToken=$NPM_TOKEN")
        self.assertNotIn("NC-201", ids(fs))

    def test_auth_password_is_critical(self):
        line = "//artifactory.example.com/api/npm/npm/:_password=" + ("b" * 16)
        fs = check(line)
        self.assertIn("NC-201", ids(fs))

    def test_basic_auth_is_critical(self):
        fs = check("_auth=" + ("c" * 20))
        self.assertIn("NC-201", ids(fs))

    def test_host_scoped_auth_with_placeholder_ok(self):
        fs = check("//registry.npmjs.org/:_authToken=${NPM_TOKEN}\nignore-scripts=true")
        self.assertEqual(fs, [])


class TestRegistries(unittest.TestCase):
    def test_official_registry_ok(self):
        fs = check("registry=https://registry.npmjs.org/")
        self.assertEqual(ids(fs), ["NC-209"])

    def test_non_npmjs_registry_high(self):
        fs = check("registry=https://npm.example.com/")
        d = {f.rule_id: f for f in fs}
        self.assertIn("NC-202", d)
        self.assertEqual(d["NC-202"].severity, "high")

    def test_scoped_registry_medium(self):
        fs = check("@myorg:registry=https://registry.example.com/npm/")
        d = {f.rule_id: f for f in fs}
        self.assertIn("NC-203", d)
        self.assertEqual(d["NC-203"].severity, "medium")

    def test_scoped_registry_official_ok(self):
        fs = check("@myorg:registry=https://registry.npmjs.org/")
        self.assertNotIn("NC-203", ids(fs))

    def test_http_registry_high(self):
        fs = check("registry=http://npm.example.com/")
        d = {f.rule_id: f for f in fs}
        self.assertIn("NC-206", d)
        self.assertEqual(d["NC-206"].severity, "high")


class TestOtherOptions(unittest.TestCase):
    def test_strict_ssl_false(self):
        fs = check("strict-ssl=false")
        self.assertIn("NC-204", ids(fs))

    def test_strict_ssl_true_ok(self):
        fs = check("strict-ssl=true")
        self.assertNotIn("NC-204", ids(fs))

    def test_onload_script_high(self):
        fs = check("onload-script=./evil.js")
        d = {f.rule_id: f for f in fs}
        self.assertIn("NC-205", d)
        self.assertEqual(d["NC-205"].severity, "high")

    def test_always_auth_with_third_party(self):
        fs = check("registry=https://npm.example.com/\nalways-auth=true")
        self.assertIn("NC-207", ids(fs))

    def test_always_auth_without_third_party_not_flagged(self):
        fs = check("always-auth=true")
        self.assertNotIn("NC-207", ids(fs))

    def test_audit_false(self):
        fs = check("audit=false")
        self.assertIn("NC-208", ids(fs))

    def test_ignore_scripts_true_removes_info(self):
        fs = check("ignore-scripts=true")
        self.assertEqual(fs, [])

    def test_ignore_scripts_false_keeps_info(self):
        fs = check("ignore-scripts=false")
        self.assertIn("NC-209", ids(fs))

    def test_comments_are_ignored(self):
        fs = check("# registry=https://npm.example.com/\nignore-scripts=true")
        self.assertEqual(fs, [])

    def test_clean_hardened_npmrc(self):
        text = "registry=https://registry.npmjs.org/\nignore-scripts=true\nstrict-ssl=true\n"
        self.assertEqual(check(text), [])


if __name__ == "__main__":
    unittest.main()
