"""Test helper utilities for Install Guard (stdlib unittest)."""

from __future__ import annotations

import contextlib
import io
import os
import sys
import tempfile

TOOLS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

EXAMPLES_DIR = os.path.join(TOOLS_DIR, "examples")


def run_cli(argv: list):
    """Run ig.cli.main(argv) in-process; return (exit_code, stdout, stderr)."""
    from ig.cli import main

    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:  # argparse errors
            code = exc.code if isinstance(exc.code, int) else 2
    return code, out.getvalue(), err.getvalue()


class TempProject:
    """Create a temporary project directory from {relative_path: text}."""

    def __init__(self, files: dict):
        self.files = files
        self._tmp = None

    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory()
        root = self._tmp.name
        for rel, content in self.files.items():
            full = os.path.join(root, rel)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as fh:
                fh.write(content)
        return root

    def __exit__(self, *exc):
        if self._tmp is not None:
            self._tmp.cleanup()


def ids(findings) -> list:
    return sorted(f.rule_id for f in findings)
