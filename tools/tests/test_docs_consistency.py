"""Docs / manifest / bundle consistency tests for the Install Guard plugin."""

import ast
import json
import os
import re
import unittest

from tests.helpers import TOOLS_DIR

from ig import __version__, catalog, data

REPO_DIR = os.path.dirname(TOOLS_DIR)
PLUGIN_DIR = os.path.join(REPO_DIR, "plugin")
SKILLS_DIR = os.path.join(PLUGIN_DIR, "skills")
REFS_DIR = os.path.join(SKILLS_DIR, "install-audit", "references")

EXPECTED_SKILLS = ["install-audit", "lockfile-diff", "package-check"]
ALLOWED_IMPORTS = {
    "__future__",
    "argparse",
    "dataclasses",
    "datetime",
    "json",
    "os",
    "re",
    "sys",
    "tomllib",
    "typing",
    "urllib.parse",
    "collections",
    "ast",
}


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def walk_files(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for name in filenames:
            out.append(os.path.join(dirpath, name))
    return out


class TestRulesCatalogueDoc(unittest.TestCase):
    def setUp(self):
        self.text = read(os.path.join(REFS_DIR, "rules-catalog.md"))

    def test_summary_table_matches_catalog(self):
        rows = re.findall(
            r"^\|\s*((?:NM|NC|LK|PY|HY)-\d{3})\s*\|\s*(critical|high|medium|low|info)\s*\|\s*(.+?)\s*\|\s*$",
            self.text,
            flags=re.M,
        )
        table = {rid: (sev, title) for rid, sev, title in rows}
        self.assertEqual(len(rows), len(catalog.RULES))
        for rule in catalog.RULES:
            self.assertIn(rule["id"], table, f"{rule['id']} missing from table")
            sev, title = table[rule["id"]]
            self.assertEqual(sev, rule["severity"], rule["id"])
            self.assertEqual(title, rule["title"], rule["id"])

    def test_every_rule_has_detail_section(self):
        for rule in catalog.RULES:
            self.assertRegex(self.text, rf"### {rule['id']} — ", f"detail section missing for {rule['id']}")

    def test_rule_ids_grouped_by_family_prefix(self):
        for rule in catalog.RULES:
            self.assertTrue(rule["id"].startswith(rule["family"] + "-"), rule["id"])

    def test_unique_ids_and_valid_severities(self):
        ids = [r["id"] for r in catalog.RULES]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(all(r["severity"] in ("critical", "high", "medium", "low", "info") for r in catalog.RULES))

    def test_family_counts(self):
        counts = {}
        for r in catalog.RULES:
            counts[r["family"]] = counts.get(r["family"], 0) + 1
        self.assertEqual(counts, {"NM": 12, "NC": 9, "LK": 10, "PY": 9, "HY": 8})
        self.assertEqual(len(catalog.RULES), 48)


class TestScoringDoc(unittest.TestCase):
    def test_scoring_doc_has_weights(self):
        text = read(os.path.join(REFS_DIR, "scoring.md"))
        self.assertIn("30", text)
        self.assertIn("BLOCK", text)
        self.assertIn("CLEAR", text)


class TestTopPackagesDoc(unittest.TestCase):
    def test_top_packages_doc_lists_every_name(self):
        text = read(os.path.join(REFS_DIR, "top-packages.md"))
        for name in data.TOP_NPM:
            self.assertIn(f"`{name}`", text)
        for name in data.TOP_PYPI:
            self.assertIn(f"`{name}`", text)
        for suffix in data.COMBOSQUAT_SUFFIXES:
            self.assertIn(f"`{suffix}`", text)


class TestManifests(unittest.TestCase):
    def test_claude_plugin_manifest(self):
        m = load_json(os.path.join(PLUGIN_DIR, ".claude-plugin", "plugin.json"))
        self.assertEqual(m["name"], "install-guard")
        self.assertEqual(m["displayName"], "Install Guard")
        self.assertEqual(m["version"], __version__)
        self.assertEqual(m["license"], "MIT")
        self.assertTrue(m["description"])
        self.assertLessEqual(len(m["description"]), 1024)
        self.assertEqual(m["icon"], "./.claude-plugin/icon.png")
        self.assertEqual(m["author"]["name"], "Human API Lab")
        self.assertIn("privacyPolicyUrl", m)

    def test_antigravity_plugin_manifest(self):
        m = load_json(os.path.join(PLUGIN_DIR, ".antigravity-plugin", "plugin.json"))
        self.assertEqual(m["name"], "install-guard")
        self.assertEqual(m["version"], __version__)
        self.assertEqual(m["logo"], "assets/icon.png")
        self.assertEqual(len(m["suggestedPrompts"]), 3)

    def test_codex_plugin_manifest(self):
        m = load_json(os.path.join(PLUGIN_DIR, ".codex-plugin", "plugin.json"))
        self.assertEqual(m["name"], "install-guard")
        self.assertEqual(m["version"], __version__)
        self.assertEqual(m["skills"], "./skills/")
        self.assertTrue(os.path.isdir(os.path.join(PLUGIN_DIR, "skills")))

    def test_gemini_extension_manifest(self):
        m = load_json(os.path.join(PLUGIN_DIR, "gemini-extension.json"))
        self.assertEqual(m["name"], "install-guard")
        self.assertEqual(m["version"], __version__)
        self.assertEqual(m["contextFileName"], "rules/GEMINI.md")
        self.assertTrue(os.path.isfile(os.path.join(PLUGIN_DIR, m["contextFileName"])))

    def test_marketplace_json(self):
        m = load_json(os.path.join(REPO_DIR, ".claude-plugin", "marketplace.json"))
        self.assertEqual(m["name"], "human-api-lab")
        self.assertEqual(len(m["plugins"]), 1)
        p = m["plugins"][0]
        self.assertEqual(p["name"], "install-guard")
        self.assertEqual(p["source"], "./plugin")
        self.assertEqual(p["category"], "security")


class TestIcons(unittest.TestCase):
    def test_icon_files_identical_and_sized(self):
        a = os.path.join(PLUGIN_DIR, ".claude-plugin", "icon.png")
        b = os.path.join(PLUGIN_DIR, "assets", "icon.png")
        self.assertTrue(os.path.isfile(a))
        self.assertTrue(os.path.isfile(b))
        with open(a, "rb") as fh:
            ba = fh.read()
        with open(b, "rb") as fh:
            bb = fh.read()
        self.assertEqual(ba, bb)
        self.assertTrue(ba.startswith(b"\x89PNG"))
        self.assertLessEqual(len(ba), 256 * 1024)
        # PNG IHDR width/height at bytes 16..24
        width = int.from_bytes(ba[16:20], "big")
        height = int.from_bytes(ba[20:24], "big")
        self.assertEqual((width, height), (512, 512))


class TestSkills(unittest.TestCase):
    def test_three_skills_exist(self):
        dirs = sorted(d for d in os.listdir(SKILLS_DIR) if os.path.isdir(os.path.join(SKILLS_DIR, d)))
        self.assertEqual(dirs, EXPECTED_SKILLS)

    def test_skill_frontmatter(self):
        for name in EXPECTED_SKILLS:
            text = read(os.path.join(SKILLS_DIR, name, "SKILL.md"))
            self.assertTrue(text.startswith("---\n"), name)
            fm = text.split("---", 2)[1]
            self.assertIn(f"name: {name}", fm)
            self.assertIn("description:", fm)
            self.assertIn("allowed-tools: Read, Grep, Glob, LS", fm)
            self.assertIn("argument-hint:", fm)

    def test_skill_reference_links_exist(self):
        for name in EXPECTED_SKILLS:
            skill_dir = os.path.join(SKILLS_DIR, name)
            text = read(os.path.join(skill_dir, "SKILL.md"))
            for link in re.findall(r"`((?:\.\./[^`]+|references/[^`]+))`", text):
                if link.startswith("../"):
                    path = os.path.normpath(os.path.join(skill_dir, link))
                else:
                    path = os.path.normpath(os.path.join(skill_dir, link))
                if os.path.splitext(path)[1] in (".md", ".json", ".txt") or path.endswith("references" + os.sep + "top-packages.md"):
                    self.assertTrue(os.path.exists(path), f"{name}: broken link {link}")

    def test_reference_files_present(self):
        expected = {
            "rules-catalog.md", "scoring.md", "report-template.md", "manifest-signals.md",
            "top-packages.md", "safe-install-runbook.md",
        }
        found = set(os.listdir(REFS_DIR))
        self.assertTrue(expected.issubset(found), expected - found)
        self.assertTrue(os.path.isfile(os.path.join(SKILLS_DIR, "package-check", "references", "name-patterns.md")))
        self.assertTrue(os.path.isfile(os.path.join(SKILLS_DIR, "lockfile-diff", "references", "lockfile-formats.md")))
        self.assertTrue(os.path.isfile(os.path.join(SKILLS_DIR, "lockfile-diff", "references", "incident-triage.md")))


class TestAgent(unittest.TestCase):
    def test_reviewer_agent(self):
        text = read(os.path.join(PLUGIN_DIR, "agents", "install-reviewer.md"))
        self.assertIn("name: install-reviewer", text)
        self.assertIn("tools: [Read, Grep, Glob, LS]", text)
        self.assertNotIn("Write", text.split("---", 2)[1])


class TestBundleHygiene(unittest.TestCase):
    def test_plugin_bundle_only_markdown_json_png(self):
        allowed_ext = {".md", ".json", ".png"}
        for path in walk_files(PLUGIN_DIR):
            base = os.path.basename(path)
            ext = os.path.splitext(base)[1]
            if base == "LICENSE":
                continue
            self.assertIn(ext, allowed_ext, f"unexpected file in plugin bundle: {path}")

    def test_no_symlinks_in_plugin(self):
        for path in walk_files(PLUGIN_DIR):
            self.assertFalse(os.path.islink(path), path)

    def test_plugin_files_under_256kb(self):
        for path in walk_files(PLUGIN_DIR):
            self.assertLessEqual(os.path.getsize(path), 256 * 1024, path)

    def test_plugin_has_no_scripts_or_hooks(self):
        for path in walk_files(PLUGIN_DIR):
            self.assertFalse(path.endswith((".py", ".sh", ".js", ".mjs", ".cjs", ".ts")), path)
        manifest = load_json(os.path.join(PLUGIN_DIR, ".claude-plugin", "plugin.json"))
        self.assertNotIn("hooks", manifest)
        self.assertNotIn("mcpServers", manifest)

    def test_readme_and_legal_files_present(self):
        for base in ("README.md", "README.ko.md", "PRIVACY.md", "SECURITY.md", "CHANGELOG.md", "LICENSE"):
            self.assertTrue(os.path.isfile(os.path.join(REPO_DIR, base)), base)
            self.assertTrue(os.path.isfile(os.path.join(PLUGIN_DIR, base)), base)
        for base in ("README.md", "README.ko.md", "MARKET_RESEARCH.md", "tools/README.md"):
            self.assertTrue(os.path.isfile(os.path.join(REPO_DIR, base)), base)


class TestCliSafety(unittest.TestCase):
    def test_ig_imports_are_stdlib_only(self):
        ig_dir = os.path.join(TOOLS_DIR, "ig")
        for name in sorted(os.listdir(ig_dir)):
            if not name.endswith(".py"):
                continue
            tree = ast.parse(read(os.path.join(ig_dir, name)), filename=name)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertIn(alias.name.split(".")[0] if alias.name != "urllib.parse" else alias.name, ALLOWED_IMPORTS, f"{name}: import {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    if node.level and node.level > 0:
                        continue
                    mod = node.module or ""
                    key = "urllib.parse" if mod.startswith("urllib.parse") else mod.split(".")[0]
                    self.assertIn(key, ALLOWED_IMPORTS, f"{name}: from {mod}")

    def test_no_dangerous_calls_in_rule_modules(self):
        ig_dir = os.path.join(TOOLS_DIR, "ig")
        banned_names = {"eval", "exec", "__import__"}
        banned_attrs = {"system", "popen", "spawn", "run", "call", "Popen"}
        for name in sorted(os.listdir(ig_dir)):
            if not name.endswith(".py"):
                continue
            tree = ast.parse(read(os.path.join(ig_dir, name)), filename=name)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    func = node.func
                    if isinstance(func, ast.Name):
                        self.assertNotIn(func.id, banned_names, f"{name}: call {func.id}()")
                    elif isinstance(func, ast.Attribute):
                        self.assertNotIn(func.attr, banned_attrs, f"{name}: call .{func.attr}()")

    def test_no_pickle_or_network_imports(self):
        ig_dir = os.path.join(TOOLS_DIR, "ig")
        banned_roots = {"socket", "requests", "pickle", "ctypes", "http", "subprocess", "shutil"}
        for name in sorted(os.listdir(ig_dir)):
            if not name.endswith(".py"):
                continue
            tree = ast.parse(read(os.path.join(ig_dir, name)), filename=name)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name.split(".")[0], banned_roots, f"{name}: import {alias.name}")
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    mod = (node.module or "").split(".")[0]
                    self.assertNotIn(mod, banned_roots, f"{name}: from {node.module}")


class TestNoSecretsOrPII(unittest.TestCase):
    def test_no_emails_outside_example_domains(self):
        for path in walk_files(REPO_DIR):
            if "/.git/" in path or "tests" in path.split(os.sep):
                continue
            if os.path.splitext(path)[1] not in (".md", ".json", ".py", ".txt", ""):
                continue
            text = read(path)
            for email in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text):
                self.assertRegex(email, r"@(?:example\.(?:com|org)|users\.noreply\.github\.com)$", f"{path}: {email}")

    def test_no_credential_like_literals(self):
        patterns = [r"ghp_[A-Za-z0-9]{20,}", r"github_pat_[A-Za-z0-9_]{20,}", r"AKIA[0-9A-Z]{16}", r"AIza[0-9A-Za-z_-]{30,}", r"xox[baprs]-[A-Za-z0-9-]{10,}"]
        for path in walk_files(REPO_DIR):
            if "/.git/" in path:
                continue
            if os.path.splitext(path)[1] not in (".md", ".json", ".py", ".txt", ""):
                continue
            text = read(path)
            for pat in patterns:
                self.assertIsNone(re.search(pat, text), f"{path}: matches {pat}")

    def test_no_korean_phone_or_rrn(self):
        for path in walk_files(REPO_DIR):
            if "/.git/" in path:
                continue
            if os.path.splitext(path)[1] not in (".md", ".json", ".py", ".txt", ""):
                continue
            text = read(path)
            self.assertIsNone(re.search(r"\b01[016789]-\d{3,4}-\d{4}\b", text), path)
            self.assertIsNone(re.search(r"\b\d{6}-[1-4]\d{6}\b", text), path)


class TestVersionAlignment(unittest.TestCase):
    def test_version_everywhere(self):
        self.assertEqual(__version__, "1.0.0")
        files = [
            os.path.join(PLUGIN_DIR, ".claude-plugin", "plugin.json"),
            os.path.join(PLUGIN_DIR, ".antigravity-plugin", "plugin.json"),
            os.path.join(PLUGIN_DIR, ".codex-plugin", "plugin.json"),
            os.path.join(PLUGIN_DIR, "gemini-extension.json"),
        ]
        for f in files:
            self.assertEqual(load_json(f)["version"], __version__, f)
        self.assertIn("1.0.0", read(os.path.join(REPO_DIR, "CHANGELOG.md")))


if __name__ == "__main__":
    unittest.main()
