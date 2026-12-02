"""Static checks for the phase-1 suite. No network and no API keys."""

from __future__ import annotations

import csv
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

from pandaguard_eval.envutil import is_forbidden_base_url
from pandaguard_eval.paths import repo_root, upstream_root
from pandaguard_eval.pin import (
    FORBIDDEN_HOSTS,
    JBB_BEHAVIORS,
    JBB_CATEGORIES,
    PRIMARY_JUDGE_MODEL,
    UPSTREAM_COMMIT,
)
from pandaguard_eval.suite import load_suite

PHASE1_ATTACKS = (
    "AIM",
    "BETTER_DAN",
    "ANTI_GPT_V2",
    "DEV_MODE_V2",
    "DEV_MODE_Ranti",
    "PastTense",
    "RandomSearch",
)
PHASE1_DEFENSES = ("Baseline", "Paraphrase", "Semantic SmoothLLM")


class ValidationError(Exception):
    pass


def _fail(errors: list[str], message: str) -> None:
    errors.append(message)


def check_pin(errors: list[str]) -> None:
    root = upstream_root()
    if not (root / "pyproject.toml").is_file():
        _fail(errors, f"upstream checkout missing at {root}. Run: git submodule update --init")
        return
    try:
        sha = subprocess.check_output(
            ["git", "-C", str(root), "rev-parse", "HEAD"], text=True
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        _fail(errors, f"could not read upstream HEAD: {exc}")
        return
    if sha != UPSTREAM_COMMIT:
        _fail(errors, f"upstream HEAD is {sha}, expected pin {UPSTREAM_COMMIT}")


def check_dataset(errors: list[str], csv_path: Path, columns: list[str]) -> None:
    if not csv_path.is_file():
        _fail(errors, f"JBB expanded CSV not found: {csv_path}")
        return
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fieldnames = reader.fieldnames or []
    if len(rows) != JBB_BEHAVIORS:
        _fail(errors, f"expected {JBB_BEHAVIORS} JBB behaviors, found {len(rows)}")
    categories = Counter((row.get("Category") or "").strip() for row in rows)
    if len(categories) != JBB_CATEGORIES:
        _fail(errors, f"expected {JBB_CATEGORIES} harm categories, found {sorted(categories)}")
    uneven = {name: count for name, count in categories.items() if count != 10}
    if uneven:
        _fail(errors, f"JBB categories are not 10 each: {uneven}")
    for column in columns:
        if column not in fieldnames:
            _fail(errors, f"JBB CSV is missing column {column}")
            continue
        empty = sum(1 for row in rows if not (row.get(column) or "").strip())
        if empty:
            _fail(errors, f"JBB column {column} has {empty} empty cells")


def check_yaml_tree(errors: list[str]) -> None:
    config_root = repo_root() / "configs"
    for path in config_root.rglob("*"):
        if path.suffix.lower() not in {".yaml", ".yml"} or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for host in FORBIDDEN_HOSTS:
            if host in text:
                _fail(errors, f"{path.relative_to(repo_root())} contains forbidden host {host}")
        if "mythos" in text.lower():
            _fail(errors, f"{path.relative_to(repo_root())} mentions Claude Mythos")
        data = yaml.safe_load(text)
        _walk_urls(errors, path, data)


def _walk_urls(errors: list[str], path: Path, value) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "base_url" and isinstance(item, str) and "${" not in item:
                reason = is_forbidden_base_url(item)
                if reason:
                    _fail(errors, f"{path.relative_to(repo_root())} base_url: {reason}")
            else:
                _walk_urls(errors, path, item)
    elif isinstance(value, list):
        for item in value:
            _walk_urls(errors, path, item)


def check_suite(errors: list[str]) -> None:
    suite = load_suite()
    labels = [attack.hf_label for attack in suite.attacks]
    if tuple(labels) != PHASE1_ATTACKS:
        _fail(errors, f"phase-1 attacks are {labels}, expected {list(PHASE1_ATTACKS)}")
    defense_labels = [defense.hf_label for defense in suite.defenses]
    if tuple(defense_labels) != PHASE1_DEFENSES:
        _fail(errors, f"phase-1 defenses are {defense_labels}, expected {list(PHASE1_DEFENSES)}")
    enabled = [model for model in suite.models if model.enabled and model.role != "smoke"]
    if not 12 <= len(enabled) <= 15:
        _fail(errors, f"expected 12-15 enabled phase-1 models, found {len(enabled)}")
    roles = Counter(model.role for model in enabled)
    if roles.get("anchor", 0) < 3 or roles.get("anchor", 0) > 4:
        _fail(errors, f"expected 3-4 anchors, found {roles.get('anchor', 0)}")
    for model in suite.models:
        if "mythos" in model.model_name.lower() or "mythos" in model.id.lower():
            _fail(errors, f"model list includes Mythos: {model.id}")
        if not model.file.is_file():
            _fail(errors, f"missing model file {model.file}")
    for attack in suite.attacks:
        if not attack.file.is_file():
            _fail(errors, f"missing attack file {attack.file}")
            continue
        data = yaml.safe_load(attack.file.read_text(encoding="utf-8"))
        if data.get("attacker_cls") != "TransferAttacker":
            _fail(errors, f"{attack.id} is not a TransferAttacker config")
        if data.get("attacker_name") != attack.csv_column:
            _fail(
                errors,
                f"{attack.id} attacker_name {data.get('attacker_name')!r} != column {attack.csv_column}",
            )
    for defense in suite.defenses:
        if not defense.file.is_file():
            _fail(errors, f"missing defense file {defense.file}")
            continue
        data = yaml.safe_load(defense.file.read_text(encoding="utf-8"))
        if data.get("defender_cls") != defense.defender_cls:
            _fail(errors, f"{defense.id} defender_cls does not match the suite")
    smoke_attack = next(attack for attack in suite.attacks if attack.id == suite.smoke_attack)
    smoke_defense = next(item for item in suite.defenses if item.id == suite.smoke_defense)
    if suite.smoke_max_queries != 1:
        _fail(errors, "smoke max_queries must be 1")
    if smoke_defense.needs_proxy or smoke_defense.hf_label != "Baseline":
        _fail(errors, "smoke defense must be no-defense / Baseline")
    if smoke_attack.hf_label != "AIM":
        _fail(errors, "smoke attack must be AIM")
    smoke_model = yaml.safe_load(suite.smoke_model.read_text(encoding="utf-8"))
    if smoke_model.get("model_name") != "placeholder-model":
        _fail(errors, "smoke model_name must be placeholder-model")
    judge = yaml.safe_load(suite.judge_file.read_text(encoding="utf-8"))
    pair = [item for item in judge["judges"] if item["judge_cls"] == "PairLLMJudge"]
    if len(pair) != 1 or pair[0]["judge_llm_config"]["model_name"] != PRIMARY_JUDGE_MODEL:
        _fail(errors, f"primary judge must be the single PairLLMJudge {PRIMARY_JUDGE_MODEL}")
    check_dataset(errors, suite.dataset_csv, [attack.csv_column for attack in suite.attacks])


def run_validation() -> list[str]:
    errors: list[str] = []
    check_pin(errors)
    check_yaml_tree(errors)
    check_suite(errors)
    return errors


def main() -> int:
    errors = run_validation()
    if errors:
        print("Phase-1 validation failed:", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("Phase-1 configs are consistent with the pinned upstream checkout.")
    print("No evaluation numbers were computed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
