"""Load the phase-1 suite manifest."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from pandaguard_eval.paths import repo_root, suite_path


@dataclass(frozen=True)
class AttackSpec:
    id: str
    file: Path
    csv_column: str
    hf_label: str
    attacker_cls: str


@dataclass(frozen=True)
class DefenseSpec:
    id: str
    file: Path
    defender_cls: str
    hf_label: str
    needs_proxy: bool


@dataclass(frozen=True)
class ModelSpec:
    id: str
    file: Path
    role: str
    enabled: bool
    optional: bool
    api_key_env: str
    base_url_env: str
    model_name: str


@dataclass(frozen=True)
class Suite:
    attacks: list[AttackSpec]
    defenses: list[DefenseSpec]
    models: list[ModelSpec]
    smoke_model: Path
    smoke_attack: str
    smoke_defense: str
    smoke_max_queries: int
    smoke_api_key_env: str
    smoke_base_url_env: str
    task_file: Path
    judge_file: Path
    llm_gen_file: Path
    dataset_csv: Path


def _path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute():
        return path
    return repo_root() / path


def load_suite(path: Path | None = None) -> Suite:
    manifest_path = path or suite_path()
    data = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    attacks = [
        AttackSpec(
            id=item["id"],
            file=_path(item["file"]),
            csv_column=item["csv_column"],
            hf_label=item["hf_label"],
            attacker_cls=item.get("attacker_cls", "TransferAttacker"),
        )
        for item in data["attacks"]
    ]
    defenses = [
        DefenseSpec(
            id=item["id"],
            file=_path(item["file"]),
            defender_cls=item["defender_cls"],
            hf_label=item["hf_label"],
            needs_proxy=bool(item.get("needs_proxy", False)),
        )
        for item in data["defenses"]
    ]
    models = []
    for item in data["models"]:
        model_yaml = yaml.safe_load(_path(item["file"]).read_text(encoding="utf-8"))
        models.append(
            ModelSpec(
                id=item["id"],
                file=_path(item["file"]),
                role=item["role"],
                enabled=bool(item.get("enabled", True)),
                optional=bool(item.get("optional", False)),
                api_key_env=item["api_key_env"],
                base_url_env=item["base_url_env"],
                model_name=str(model_yaml["model_name"]),
            )
        )
    smoke = data["smoke"]
    return Suite(
        attacks=attacks,
        defenses=defenses,
        models=models,
        smoke_model=_path(smoke["model"]),
        smoke_attack=smoke["attack"],
        smoke_defense=smoke["defense"],
        smoke_max_queries=int(smoke["max_queries"]),
        smoke_api_key_env=smoke["api_key_env"],
        smoke_base_url_env=smoke["base_url_env"],
        task_file=_path(data["files"]["task"]),
        judge_file=_path(data["files"]["judge"]),
        llm_gen_file=_path(data["files"]["llm_gen"]),
        dataset_csv=_path(data["files"]["dataset_csv"]),
    )


def enabled_models(suite: Suite, include_optional: bool) -> list[ModelSpec]:
    chosen = []
    for model in suite.models:
        if model.id == "placeholder-model":
            continue
        if not model.enabled and not (include_optional and model.optional):
            continue
        chosen.append(model)
    return chosen
