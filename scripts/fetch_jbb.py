#!/usr/bin/env python3
"""Check that the pinned submodule still has the 100 JBB behaviors."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pandaguard_eval.fetch_jbb import main

if __name__ == "__main__":
    raise SystemExit(main())
