"""Tests for ig.lockfile_rules — LK-301..LK-309 and lockfile parsers."""

import unittest

from tests.helpers import TOOLS_DIR, ids  # noqa: F401

from ig import lockfile_rules


def E(name="pkg", version="1.0.0", resolved="", integrity="", script=False, link=False):
    return {
        "name": name,
        "version": version,
        "resolved": resolved,
        "integrity": integrity,
        "has_install_script": script,
        "link": link,
    }


GOOD = E(
    "lodash@4",
    "4.17.21",
    "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
    "sha512-abc",
)
GOOD = dict(GOOD, name="lodash")


class TestParseNpmLock(unittest.TestCase):
    def test_v3_packages_parsed(self):
        lock = {
            "lockfileVersion": 3,
            "packages": {
                "": {"name": "app", "dependencies": {"a": "1"}},
                "node_modules/a": {"version": "1.0.0", "resolved": "https://registry.npmjs.org/a/-/a-1.0.0.tgz", "integrity": "sha512-x"},
                "node_modules/@scope/b": {"version": "2.0.0", "resolved": "https://registry.npmjs.org/@scope/b/-/b-2.0.0.tgz", "integrity": "sha512-y"},
            },
        }
        entries = lockfile_rules.parse_npm_lock(lock)
        self.assertEqual([e["name"] for e in entries], ["@scope/b", "a"])

    def test_nested_node_modules_name_taken_after_last_prefix(self):
        lock = {"packages": {"node_modules/a/node_modules/c": {"version": "1.0.0", "resolved": "", "integrity": ""}}}
        entries = lockfile_rules.parse_npm_lock(lock)
        self.assertEqual(entries[0]["name"], "c")

    def test_has_install_script_flag(self):
        lock = {"packages": {"node_modules/a": {"version": "1.0.0", "hasInstallScript": True}}}
        entries = lockfile_rules.parse_npm_lock(lock)
        self.assertTrue(entries[0]["has_install_script"])

    def test_link_flag(self):
        lock = {"packages": {"node_modules/app-a": {"resolved": "packages/app-a", "link": True}}}
        entries = lockfile_rules.parse_npm_lock(lock)
        self.assertTrue(entries[0]["link"])

    def test_v1_dependencies_tree(self):
        lock = {
            "lockfileVersion": 1,
            "dependencies": {
                "a": {
                    "version": "1.0.0",
                    "resolved": "https://registry.npmjs.org/a/-/a-1.0.0.tgz",
                    "integrity": "sha512-x",
                    "dependencies": {"b": {"version": "2.0.0", "resolved": "https://registry.npmjs.org/b/-/b-2.0.0.tgz", "integrity": "sha512-y"}},
                }
            },
        }
        entries = lockfile_rules.parse_npm_lock(lock)
        self.assertEqual(sorted(e["name"] for e in entries), ["a", "b"])

    def test_empty_lock(self):
        self.assertEqual(lockfile_rules.parse_npm_lock({}), [])


class TestCheckEntries(unittest.TestCase):
    def test_good_entry_has_no_findings(self):
        self.assertEqual(lockfile_rules.check_entries("package-lock.json", [GOOD]), [])

    def test_non_npmjs_host_is_lk301(self):
        fs = lockfile_rules.check_entries("package-lock.json", [E("evil", "1.0.0", "https://npm.example.com/evil/-/evil-1.0.0.tgz", "sha512-x")])
        self.assertEqual(ids(fs), ["LK-301"])

    def test_http_resolved_is_lk302(self):
        fs = lockfile_rules.check_entries("package-lock.json", [E("a", "1.0.0", "http://registry.npmjs.org/a/-/a-1.0.0.tgz", "sha512-x")])
        self.assertIn("LK-302", ids(fs))

    def test_missing_integrity_is_lk303(self):
        fs = lockfile_rules.check_entries("package-lock.json", [E("a", "1.0.0", "https://registry.npmjs.org/a/-/a-1.0.0.tgz", "")])
        self.assertEqual(ids(fs), ["LK-303"])

    def test_install_script_is_lk304(self):
        fs = lockfile_rules.check_entries("package-lock.json", [dict(GOOD, has_install_script=True)])
        self.assertEqual(ids(fs), ["LK-304"])

    def test_file_escape_is_lk305(self):
        fs = lockfile_rules.check_entries("package-lock.json", [E("local", "1.0.0", "file:../outside/local")])
        self.assertIn("LK-305", ids(fs))

    def test_file_inside_project_not_flagged(self):
        fs = lockfile_rules.check_entries("package-lock.json", [E("local", "1.0.0", "file:vendor/local")])
        self.assertNotIn("LK-305", ids(fs))

    def test_git_resolved_is_lk306(self):
        fs = lockfile_rules.check_entries("package-lock.json", [E("g", "1.0.0", "git+ssh://example.com/example/g.git#abc")])
        self.assertEqual(ids(fs), ["LK-306"])

    def test_typosquat_name_is_lk308(self):
        fs = lockfile_rules.check_entries(
            "package-lock.json", [E("lodahs", "4.17.12", "https://registry.npmjs.org/lodahs/-/lodahs-4.17.12.tgz", "sha512-x")]
        )
        self.assertEqual(ids(fs), ["LK-308"])

    def test_sha1_integrity_is_lk309(self):
        fs = lockfile_rules.check_entries("package-lock.json", [dict(GOOD, integrity="sha1-abc123")])
        self.assertEqual(ids(fs), ["LK-309"])

    def test_link_entry_skipped(self):
        fs = lockfile_rules.check_entries("package-lock.json", [E("app-a", "0.0.0", "packages/app-a", "", link=True)])
        self.assertEqual(fs, [])

    def test_evidence_clipped_to_first_12(self):
        entries = [
            E(f"pkg{i}", "1.0.0", f"https://npm.example.com/pkg{i}/-/{i}.tgz", "sha512-x") for i in range(15)
        ]
        fs = lockfile_rules.check_entries("package-lock.json", entries)
        d = {x.rule_id: x for x in fs}
        self.assertEqual(len(d["LK-301"].evidence), 12)
        self.assertIn("15", d["LK-301"].message)


class TestOtherLockfiles(unittest.TestCase):
    def test_pnpm_tarball_non_registry(self):
        text = "packages:\n  lodash@4.17.21:\n    resolution: {integrity: sha512-abc}\n    tarball: https://npm.example.com/lodash.tgz\n"
        fs = lockfile_rules.scan_pnpm_lock("pnpm-lock.yaml", text)
        self.assertIn("LK-301", ids(fs))

    def test_pnpm_package_key_typosquat(self):
        text = "packages:\n  lodahs@4.17.12:\n    resolution: {integrity: sha512-abc}\n"
        fs = lockfile_rules.scan_pnpm_lock("pnpm-lock.yaml", text)
        self.assertIn("LK-308", ids(fs))

    def test_pnpm_sha1_integrity(self):
        text = "packages:\n  lodash@4.17.21:\n    resolution: {integrity: sha1-abc}\n"
        fs = lockfile_rules.scan_pnpm_lock("pnpm-lock.yaml", text)
        self.assertIn("LK-309", ids(fs))

    def test_yarn_resolved_non_registry(self):
        text = '# yarn lockfile v1\n\nevil@^1.0.0:\n  version "1.0.0"\n  resolved "https://npm.example.com/evil-1.0.0.tgz"\n'
        fs = lockfile_rules.scan_yarn_lock("yarn.lock", text)
        self.assertIn("LK-301", ids(fs))

    def test_yarn_clean_entry(self):
        text = 'lodash@^4.17.21:\n  version "4.17.21"\n  resolved "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz"\n  integrity sha512-abc\n'
        fs = lockfile_rules.scan_yarn_lock("yarn.lock", text)
        self.assertEqual(fs, [])


class TestManifestCrossCheck(unittest.TestCase):
    def test_missing_dependency_detected(self):
        missing = lockfile_rules.missing_manifest_deps(["lodash", "axios"], [E("lodash", "4.17.21")])
        self.assertEqual(missing, ["axios"])

    def test_scoped_dependency_present(self):
        missing = lockfile_rules.missing_manifest_deps(["@scope/pkg"], [E("@scope/pkg", "1.0.0")])
        self.assertEqual(missing, [])

    def test_all_present(self):
        self.assertEqual(lockfile_rules.missing_manifest_deps(["a"], [E("a", "1.0.0")]), [])


if __name__ == "__main__":
    unittest.main()
