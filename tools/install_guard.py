#!/usr/bin/env python3
"""Install Guard — command line entry point.

Usage examples::

    python3 install_guard.py scan --path .
    python3 install_guard.py scan --path . --format md --out "Install Safety Report.md"
    python3 install_guard.py scan --path . --format json --fail-on high
    python3 install_guard.py namecheck --name lodahs --ecosystem npm
    python3 install_guard.py diff --before before-lock.json --after after-lock.json
    python3 install_guard.py rules

Standard library only (Python 3.11+ for tomllib; everything else works on 3.9+).
No network, no subprocesses, no file writes except the report path you pass.
"""

import os
import sys

# Allow running the script from any working directory.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ig.cli import main  # noqa: E402  (path set above)

if __name__ == "__main__":
    sys.exit(main())
