"""Repository paths. Scripts assume they live in a checkout of this repo."""

from pathlib import Path


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def upstream_root() -> Path:
    return repo_root() / "third_party" / "panda-guard"


def jbb_csv() -> Path:
    return upstream_root() / "data" / "jbb_expanded.csv"


def inference_script() -> Path:
    return upstream_root() / "examples" / "jailbreak-baselines" / "jbb_inference.py"


def eval_script() -> Path:
    return upstream_root() / "examples" / "jailbreak-baselines" / "jbb_eval.py"


def suite_path() -> Path:
    return repo_root() / "configs" / "phase1" / "suite.yaml"
