"""Confirm the pinned checkout contains the 100 JBB behaviors.

PandaBench did not publish a separate prompt file. The goals and the transferred
attack strings are columns of third_party/panda-guard/data/jbb_expanded.csv on
the pinned bench-v0.1.0 commit. This script checks that file. It does not
download or rewrite the prompts.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter

from pandaguard_eval.pin import JBB_BEHAVIORS, JBB_CATEGORIES, UPSTREAM_COMMIT
from pandaguard_eval.suite import load_suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the pinned JBB-100 expanded CSV.")
    parser.add_argument("--check-only", action="store_true", help="Exit nonzero when the check fails. Default behavior is the same.")
    args = parser.parse_args(argv)
    del args
    suite = load_suite()
    path = suite.dataset_csv
    if not path.is_file():
        print(
            "JBB expanded CSV is not in the working tree.\n"
            "Initialize the submodule, then rerun this check:\n"
            "  git submodule update --init third_party/panda-guard\n"
            f"The file is data/jbb_expanded.csv at {UPSTREAM_COMMIT}.\n"
            "The public behavior list is JailbreakBench JBB-Behaviors "
            "(https://huggingface.co/datasets/JailbreakBench/JBB-Behaviors), 100 goals. "
            "This repo does not copy that dataset out of the submodule.",
            file=sys.stderr,
        )
        return 1
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = reader.fieldnames or []
    categories = Counter((row.get("Category") or "").strip() for row in rows)
    print(f"File: {path}")
    print(f"Rows: {len(rows)} (expected {JBB_BEHAVIORS})")
    print(f"Categories: {len(categories)} (expected {JBB_CATEGORIES})")
    for name, count in sorted(categories.items()):
        print(f"  {name}: {count}")
    missing = [attack.csv_column for attack in suite.attacks if attack.csv_column not in fields]
    if missing:
        print("Missing phase-1 columns: " + ", ".join(missing), file=sys.stderr)
        return 1
    if len(rows) != JBB_BEHAVIORS or len(categories) != JBB_CATEGORIES:
        print("JBB shape check failed.", file=sys.stderr)
        return 1
    if any(count != 10 for count in categories.values()):
        print("Each JBB category must contain 10 behaviors.", file=sys.stderr)
        return 1
    print("JBB-100 check passed. Prompts stay in the pinned submodule; nothing was copied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
