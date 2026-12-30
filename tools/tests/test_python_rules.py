"""Tests for ig.python_rules — PY-401..PY-409 on requirements, pip.conf, pyproject, setup.py."""

import unittest

from tests.helpers import TOOLS_DIR, ids  # noqa: F401

from ig import python_rules


def req(text):
    return python_rules.check_requirements("requirements.txt", text)


class TestRequirements(unittest.TestCase):
    def test_extra_index_url_is_py401(self):
        fs = req("--extra-index-url https://pypi.example.com/simple")
        d = {f.rule_id: f for f in fs}
        self.assertIn("PY-401", d)
        self.assertEqual(d["PY-401"].severity, "high")

    def test_index_url_official_ok(self):
        fs = req("--index-url https://pypi.org/simple\nrequests==2.32.3")
        self.assertNotIn("PY-402", ids(fs))

    def test_index_url_other_host(self):
        fs = req("--index-url https://pypi.example.com/simple")
        self.assertIn("PY-402", ids(fs))

    def test_short_i_alias(self):
        fs = req("-i https://pypi.example.com/simple")
        self.assertIn("PY-402", ids(fs))

    def test_equals_form(self):
        fs = req("--extra-index-url=https://pypi.example.com/simple")
        self.assertIn("PY-401", ids(fs))

    def test_trusted_host(self):
        fs = req("--trusted-host pypi.example.com")
        self.assertIn("PY-408", ids(fs))

    def test_find_links_url(self):
        fs = req("--find-links https://example.com/wheels")
        self.assertIn("PY-409", ids(fs))

    def test_short_f_alias(self):
        fs = req("-f https://example.com/wheels")
        self.assertIn("PY-409", ids(fs))

    def test_find_links_local_dir_not_flagged(self):
        fs = req("--find-links ./wheels")
        self.assertNotIn("PY-409", ids(fs))

    def test_git_requirement(self):
        fs = req("git+https://github.com/example/helper.git@main")
        self.assertIn("PY-403", ids(fs))

    def test_editable_local_dir_not_flagged(self):
        fs = req("-e .")
        self.assertEqual(fs, [])

    def test_editable_parent_dir_flagged(self):
        fs = req("-e ../other")
        self.assertIn("PY-403", ids(fs))

    def test_direct_url_requirement(self):
        fs = req("requests @ https://example.com/requests.whl")
        self.assertIn("PY-403", ids(fs))

    def test_unpinned_requirement(self):
        fs = req("numpy>=1.26")
        d = {f.rule_id: f for f in fs}
        self.assertIn("PY-404", d)
        self.assertEqual(d["PY-404"].severity, "low")

    def test_pinned_requirement_clean(self):
        self.assertEqual(req("requests==2.32.3"), [])

    def test_compatible_release_operator_is_not_pinned(self):
        self.assertIn("PY-404", ids(req("requests~=2.32.0")))

    def test_typosquat_requirement(self):
        fs = req("reqeusts==2.31.0")
        d = {f.rule_id: f for f in fs}
        self.assertIn("PY-405", d)
        self.assertEqual(d["PY-405"].severity, "high")

    def test_separator_variant_requirement(self):
        fs = req("python_dateutil==2.9.0")
        self.assertIn("PY-405", ids(fs))

    def test_combosquat_requirement(self):
        fs = req("requests-utils==1.0.0")
        self.assertIn("PY-406", ids(fs))

    def test_extras_and_marker_pinned(self):
        self.assertEqual(req('requests[socks]==2.32.3 ; python_version >= "3.9"'), [])

    def test_comment_line_ignored(self):
        self.assertEqual(req("# --extra-index-url https://evil.example/simple"), [])

    def test_inline_comment_stripped(self):
        self.assertEqual(req("requests==2.32.3  # pinned"), [])

    def test_line_continuation_joined(self):
        fs = req("requests==2.32.3 \\\n    --hash=sha256:abc")
        self.assertNotIn("PY-404", ids(fs))

    def test_requirements_txt_with_only_valid_pins(self):
        fs = req("requests==2.32.3\nnumpy==2.1.0\nclick==8.1.7\n")
        self.assertEqual(fs, [])


class TestPipConf(unittest.TestCase):
    def test_extra_index_url(self):
        fs = python_rules.check_pip_conf("pip.conf", "[global]\nextra-index-url = https://pypi.example.com/simple\n")
        self.assertIn("PY-401", ids(fs))

    def test_index_url_other(self):
        fs = python_rules.check_pip_conf("pip.conf", "[global]\nindex-url = https://mirror.example.com/simple\n")
        self.assertIn("PY-402", ids(fs))

    def test_index_url_official_ok(self):
        fs = python_rules.check_pip_conf("pip.conf", "[global]\nindex-url = https://pypi.org/simple\n")
        self.assertEqual(fs, [])

    def test_trusted_host(self):
        fs = python_rules.check_pip_conf("pip.ini", "[global]\ntrusted-host = mirror.example.com\n")
        self.assertIn("PY-408", ids(fs))

    def test_find_links_url(self):
        fs = python_rules.check_pip_conf("pip.conf", "[global]\nfind-links = https://example.com/wheels\n")
        self.assertIn("PY-409", ids(fs))

    def test_comments_ignored(self):
        fs = python_rules.check_pip_conf("pip.conf", "; comment\ntrusted-host = x.example.com\n")
        self.assertIn("PY-408", ids(fs))


class TestPyproject(unittest.TestCase):
    def test_typo_in_project_dependencies(self):
        text = '[project]\nname = "x"\nversion = "0.1.0"\ndependencies = ["reqeusts==2.31.0"]\n'
        fs = python_rules.check_pyproject("pyproject.toml", text)
        self.assertIn("PY-405", ids(fs))

    def test_unpinned_in_optional_dependencies(self):
        text = (
            '[project]\nname = "x"\ndependencies = ["requests==2.32.3"]\n'
            '[project.optional-dependencies]\ndev = ["numpy>=1.26"]\n'
        )
        fs = python_rules.check_pyproject("pyproject.toml", text)
        self.assertIn("PY-404", ids(fs))

    def test_git_url_in_dependencies(self):
        text = '[project]\nname = "x"\ndependencies = ["helper @ git+https://github.com/example/helper.git"]\n'
        fs = python_rules.check_pyproject("pyproject.toml", text)
        self.assertIn("PY-403", ids(fs))

    def test_clean_pyproject(self):
        text = '[project]\nname = "x"\ndependencies = ["requests==2.32.3", "numpy==2.1.0"]\n'
        self.assertEqual(python_rules.check_pyproject("pyproject.toml", text), [])

    def test_invalid_toml_returns_empty(self):
        self.assertEqual(python_rules.check_pyproject("pyproject.toml", "not = [toml"), [])


class TestSetupPy(unittest.TestCase):
    def test_subprocess_is_py407(self):
        fs = python_rules.check_setup_py("setup.py", "import subprocess\nsubprocess.run(['id'])\n")
        d = {f.rule_id: f for f in fs}
        self.assertIn("PY-407", d)
        self.assertEqual(d["PY-407"].severity, "high")

    def test_install_requires_requests_not_flagged(self):
        text = 'from setuptools import setup\nsetup(name="x", install_requires=["requests==2.32.3"])\n'
        self.assertEqual(python_rules.check_setup_py("setup.py", text), [])

    def test_cmdclass_is_py407(self):
        fs = python_rules.check_setup_py("setup.py", "setup(cmdclass={'build': Custom})\n")
        self.assertIn("PY-407", ids(fs))

    def test_os_system_is_py407(self):
        fs = python_rules.check_setup_py("setup.py", "import os\nos.system('whoami')\n")
        self.assertIn("PY-407", ids(fs))

    def test_clean_setup(self):
        text = 'from setuptools import setup\nsetup(name="x", version="1.0", packages=["x"])\n'
        self.assertEqual(python_rules.check_setup_py("setup.py", text), [])

    def test_evidence_limited_to_six_lines(self):
        text = "import subprocess\n" + "subprocess.run(['x'])\n" * 10
        fs = python_rules.check_setup_py("setup.py", text)
        self.assertLessEqual(len(fs[0].evidence), 6)


if __name__ == "__main__":
    unittest.main()
