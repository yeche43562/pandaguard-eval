#!/usr/bin/env python3
"""Aggregate PAIR ASR. Refuses to invent numbers when no judged files exist."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pandaguard_eval.aggregate import main

if __name__ == "__main__":
    raise SystemExit(main())
