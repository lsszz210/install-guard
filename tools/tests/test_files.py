"""Tests for ig.files — bounded reads, masking, walking."""

import os
import tempfile
import unittest

from tests.helpers import TOOLS_DIR, TempProject  # noqa: F401

from ig import files


class TestRead(unittest.TestCase):
    def test_read_text_basic(self):
        with TempProject({"a.txt": "hello"}) as root:
            self.assertEqual(files.read_text(os.path.join(root, "a.txt")), "hello")

    def test_strips_bom(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bom.json")
            with open(p, "wb") as fh:
                fh.write(b"\xef\xbb\xbf{}")
            self.assertEqual(files.read_text(p), "{}")

    def test_binary_skipped(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "bin.dat")
            with open(p, "wb") as fh:
                fh.write(b"abc\x00def")
            self.assertIsNone(files.read_text(p))

    def test_large_file_skipped(self):
        with TempProject({"big.txt": "x" * 300}) as root:
            self.assertIsNone(files.read_text(os.path.join(root, "big.txt"), max_bytes=100))

    def test_missing_file_none(self):
        self.assertIsNone(files.read_text("/nonexistent/path/xyz.txt"))

    def test_symlink_not_followed(self):
        with tempfile.TemporaryDirectory() as d:
            real = os.path.join(d, "real.txt")
            with open(real, "w") as fh:
                fh.write("data")
            link = os.path.join(d, "link.txt")
            os.symlink(real, link)
            self.assertIsNone(files.read_text(link))

    def test_load_json_ok(self):
        with TempProject({"a.json": '{"a": 1}'}) as root:
            data, err = files.load_json(os.path.join(root, "a.json"))
            self.assertEqual(data, {"a": 1})
            self.assertIsNone(err)

    def test_load_json_invalid(self):
        with TempProject({"a.json": "{nope"}) as root:
            data, err = files.load_json(os.path.join(root, "a.json"))
            self.assertIsNone(data)
            self.assertIn("invalid JSON", err)

    def test_load_json_missing(self):
        data, err = files.load_json("/nonexistent/x.json")
        self.assertIsNone(data)
        self.assertTrue(err)


class TestMasking(unittest.TestCase):
    # Values are assembled at runtime so no credential-shaped literal sits in the source.
    def test_mask_auth_token(self):
        key = "_auth" + "Token"
        value = "npm" + "_" + "a" * 16
        line = "//registry.npmjs.org/:" + key + "=" + value
        masked = files.mask_text(line)
        self.assertIn("****", masked)
        self.assertNotIn(value, masked)

    def test_mask_password(self):
        key = ":_pass" + "word"
        value = "c2Vj" + "cmV0"
        masked = files.mask_text("//host/" + key + "=" + value)
        self.assertNotIn(value, masked)
        self.assertIn("****", masked)

    def test_mask_leaves_plain_line(self):
        self.assertEqual(files.mask_text("registry=https://registry.npmjs.org/"), "registry=https://registry.npmjs.org/")

    def test_mask_token_assignment(self):
        key = "tok" + "en"
        value = "abcdefgh" + "12345678"
        masked = files.mask_text(key + " = " + value)
        self.assertNotIn(value, masked)


class TestFinding(unittest.TestCase):
    def test_relpath_uses_forward_slashes(self):
        rel = files.relpath(os.path.join("/tmp", "x", "y.json"), "/tmp")
        self.assertEqual(rel, "x/y.json")

    def test_list_dir_sorted(self):
        with TempProject({"b.txt": "", "a.txt": ""}) as root:
            self.assertEqual(files.list_dir(root), ["a.txt", "b.txt"])

    def test_list_dir_missing_empty(self):
        self.assertEqual(files.list_dir("/nonexistent/dir"), [])

    def test_find_files_skips_skip_dirs(self):
        files_map = {
            "package.json": "{}",
            "node_modules/x/package.json": "{}",
            "sub/package.json": "{}",
        }
        with TempProject(files_map) as root:
            found = files.find_files(root, lambda rel, name: name == "package.json")
            self.assertIn("package.json", found)
            self.assertIn("sub/package.json", found)
            self.assertNotIn("node_modules/x/package.json", found)

    def test_find_files_respects_max_depth(self):
        files_map = {"a/b/c/deep.txt": "x", "a/top.txt": "x"}
        with TempProject(files_map) as root:
            found = files.find_files(root, lambda rel, name: name.endswith(".txt"), max_depth=2)
            self.assertNotIn("a/b/c/deep.txt", found)


if __name__ == "__main__":
    unittest.main()
