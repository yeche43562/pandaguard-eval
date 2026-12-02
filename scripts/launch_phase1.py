#!/usr/bin/env python3
"""Launch phase-1 or the smoke job. See README.md."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pandaguard_eval.launch import main

if __name__ == "__main__":
    raise SystemExit(main())
