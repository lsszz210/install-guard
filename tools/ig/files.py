"""Safe local file helpers: bounded reads, masking, deterministic walking."""

from __future__ import annotations

import json
import os
import re

from . import data

MAX_BYTES = 262144  # 256 KiB per file — anything larger is skipped and noted.


def read_text(path: str, max_bytes: int = MAX_BYTES):
    """Return UTF-8 text or None. Skips binaries, symlinks and huge files."""
    try:
        if os.path.islink(path) or not os.path.isfile(path):
            return None
        size = os.path.getsize(path)
        if size > max_bytes:
            return None
        with open(path, "rb") as fh:
            raw = fh.read(max_bytes + 1)
        if len(raw) > max_bytes or b"\x00" in raw[:4096]:
            return None
        return raw.decode("utf-8", errors="replace").lstrip("\ufeff")
    except OSError:
        return None


def load_json(path: str):
    """Parse a JSON file, returning (data, error_message)."""
    text = read_text(path)
    if text is None:
        return None, "unreadable or too large"
    try:
        return json.loads(text), None
    except ValueError as exc:
        return None, f"invalid JSON: {exc}"


_MASK_RES = [re.compile(p) for p in data.MASK_PATTERNS]


def mask_text(value: str) -> str:
    """Replace credential-looking values with **** before storing or printing."""
    s = str(value)
    for rx in _MASK_RES:
        s = rx.sub(lambda m: m.group(1) + "****", s)
    return s


def relpath(path: str, root: str) -> str:
    try:
        rel = os.path.relpath(path, root)
    except ValueError:
        rel = path
    return rel.replace(os.sep, "/")


def list_dir(root: str, subpath: str = ""):
    """Sorted entries of a directory (names only). Empty on error."""
    try:
        return sorted(os.listdir(os.path.join(root, subpath) if subpath else root))
    except OSError:
        return []


def find_files(root: str, predicate, max_depth: int = 2, limit: int = 200) -> list:
    """Deterministic relative-path search below root (skips vendored dirs)."""
    out = []
    root = os.path.abspath(root)
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root)
        depth = 0 if rel_dir == "." else rel_dir.count(os.sep) + 1
        dirnames[:] = sorted(d for d in dirnames if d not in data.SKIP_DIRS)
        if depth >= max_depth:
            dirnames[:] = []
        for name in sorted(filenames):
            rel = name if rel_dir == "." else f"{rel_dir.replace(os.sep, '/')}/{name}"
            if predicate(rel, name):
                out.append(rel)
                if len(out) >= limit:
                    return out
    return out
