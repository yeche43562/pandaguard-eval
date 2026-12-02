#!/usr/bin/env python3
"""Check phase-1 configs against the pinned checkout. No API calls."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pandaguard_eval.validate import main

if __name__ == "__main__":
    raise SystemExit(main())
