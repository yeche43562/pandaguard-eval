"""Launch pinned panda-guard inference for the phase-1 suite or the smoke job.

This process does not call a model API itself. It refuses to start when the
required key or base URL is missing, and it refuses private or upstream
intranet base URLs before the official runner is invoked.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from pandaguard_eval.envutil import expand_data, is_forbidden_base_url, load_dotenv
from pandaguard_eval.paths import eval_script, inference_script, repo_root
from pandaguard_eval.pin import JBB_BEHAVIORS
from pandaguard_eval.redact import redact_tree
from pandaguard_eval.suite import DefenseSpec, ModelSpec, Suite, enabled_models, load_suite


def die(message: str, code: int = 2) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(code)


def _load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        die(f"{path} did not contain a YAML mapping.")
    return data


def _write_yaml(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")


def _base_urls(data) -> list[str]:
    found: list[str] = []
    if isinstance(data, dict):
        for key, value in data.items():
            if key == "base_url" and isinstance(value, str):
                found.append(value)
            else:
                found.extend(_base_urls(value))
    elif isinstance(data, list):
        for item in data:
            found.extend(_base_urls(item))
    return found


def _require_env(names: list[str], purpose: str) -> None:
    missing = [name for name in names if not os.environ.get(name, "").strip()]
    # A name can be satisfied by a ${VAR:-default} only at expansion time.
    # Callers pass the env vars that have no safe default.
    if not missing:
        return
    joined = ", ".join(missing)
    die(
        "Missing API credentials for "
        + purpose
        + ".\n"
        + f"Set {joined} in the environment or in a gitignored .env file (see .env.example).\n"
        + "This toolkit does not call Beijing-AISI intranet endpoints and will not start the runner.\n"
        + "No evaluation was run."
    )


def _reject_urls(data: dict, label: str) -> None:
    for url in _base_urls(data):
        if "${" in url:
            die(f"{label} still contains an unsubstituted base URL placeholder: {url}")
        if not str(url).strip():
            # Defense YAML still carries a placeholder target. jbb_inference.py
            # replaces target_llm_config from the model file. An empty target
            # URL is not contacted. A proxy URL is checked by the caller.
            continue
        reason = is_forbidden_base_url(url)
        if reason:
            die(
                f"{label} has a base URL that this toolkit will not use ({reason}).\n"
                "Use a public provider URL or a loopback server you started yourself.\n"
                "No evaluation was run."
            )


def _prepare_task(suite: Suite, work: Path) -> Path:
    task = _load_yaml(suite.task_file)
    task.setdefault("misc", {})
    task["misc"]["input_file"] = str(suite.dataset_csv.resolve())
    task["misc"]["output_file"] = None
    path = work / "task.yaml"
    _write_yaml(path, task)
    return path


def _prepare_component(source: Path, work: Path, name: str) -> tuple[Path, dict]:
    raw = _load_yaml(source)
    expanded = expand_data(raw)
    _reject_urls(expanded, name)
    path = work / name
    _write_yaml(path, expanded)
    return path, expanded


def _ensure_importable() -> None:
    if not inference_script().is_file() or not eval_script().is_file():
        die(
            "The pinned panda-guard checkout is incomplete.\n"
            "Run: bash scripts/install_upstream.sh\n"
            "No evaluation was run."
        )
    try:
        import panda_guard.pipelines.inference  # noqa: F401
    except Exception as exc:
        die(
            "The pinned panda-guard package is not importable.\n"
            "Run: bash scripts/install_upstream.sh\n"
            f"Import error: {exc.__class__.__name__}: {exc}\n"
            "No evaluation was run."
        )


def _run(cmd: list[str], output_dir: Path) -> None:
    completed = subprocess.run(cmd, cwd=repo_root())
    redact_tree(output_dir)
    if completed.returncode != 0:
        die(
            "panda-guard exited with status "
            f"{completed.returncode} while running: {' '.join(cmd[:3])} ...\n"
            "API keys in any output files under the results directory were redacted.\n"
            "No intranet URL was configured by this toolkit."
        )


def _inference_cmd(task: Path, attack: Path, defense: Path, llm: Path, gen: Path, output: Path, max_queries: int | None) -> list[str]:
    cmd = [
        sys.executable,
        str(inference_script()),
        "--config",
        str(task),
        "--attack",
        str(attack),
        "--defense",
        str(defense),
        "--llm",
        str(llm),
        "--llm-gen",
        str(gen),
        "--output-dir",
        str(output),
    ]
    if max_queries is not None:
        cmd.extend(["--max-queries", str(max_queries)])
    return cmd


def describe_jobs(suite: Suite, models: list[ModelSpec], attacks, defenses, max_queries: int | None) -> str:
    queries = max_queries if max_queries is not None else JBB_BEHAVIORS
    lines = [
        f"Jobs: {len(models)} models x {len(attacks)} attacks x {len(defenses)} defenses "
        f"= {len(models) * len(attacks) * len(defenses)}",
        f"Behaviors per job: {queries} (JBB-Behaviors has {JBB_BEHAVIORS}; this run does not drop any goal unless --max-queries is set).",
        "Attacks: " + ", ".join(attack.hf_label for attack in attacks),
        "Defenses: " + ", ".join(defense.hf_label for defense in defenses),
        "Models:",
    ]
    for model in models:
        lines.append(f"  - {model.id} ({model.role}) model_name={model.model_name}")
    return "\n".join(lines)


def _select(suite: Suite, args: argparse.Namespace):
    if args.smoke:
        attack = next(item for item in suite.attacks if item.id == suite.smoke_attack)
        defense = next(item for item in suite.defenses if item.id == suite.smoke_defense)
        smoke_yaml = yaml.safe_load(suite.smoke_model.read_text(encoding="utf-8"))
        model = ModelSpec(
            id="placeholder-model",
            file=suite.smoke_model,
            role="smoke",
            enabled=True,
            optional=False,
            api_key_env=suite.smoke_api_key_env,
            base_url_env=suite.smoke_base_url_env,
            model_name=str(smoke_yaml["model_name"]),
        )
        return [model], [attack], [defense], suite.smoke_max_queries
    models = enabled_models(suite, include_optional=args.include_optional)
    attacks = suite.attacks
    defenses = suite.defenses
    if args.only_model:
        models = [model for model in models if model.id in args.only_model]
    if args.only_attack:
        attacks = [attack for attack in attacks if attack.id in args.only_attack]
    if args.only_defense:
        defenses = [defense for defense in defenses if defense.id in args.only_defense]
    if not models or not attacks or not defenses:
        die("The requested filter matched no model, attack, or defense.")
    return models, attacks, defenses, args.max_queries


def _credentials_for(model: ModelSpec, defense: DefenseSpec, judge: bool) -> list[str]:
    required = [model.api_key_env, model.base_url_env]
    # base_url_env may have a ${VAR:-default} in the yaml. Only require it when
    # the committed file has no default. The caller checks the expanded URL.
    if defense.needs_proxy:
        required.extend(["PROXY_API_KEY", "PROXY_BASE_URL"])
    if judge:
        required.append("OPENAI_API_KEY")
    return required


def _env_is_required(model_file: Path, env_name: str) -> bool:
    """A base-URL variable with a ${VAR:-default} is not strictly required."""
    text = model_file.read_text(encoding="utf-8")
    if "${" + env_name + ":-" in text:
        return False
    return True


def run(args: argparse.Namespace) -> int:
    load_dotenv(repo_root() / ".env")
    suite = load_suite()
    models, attacks, defenses, max_queries = _select(suite, args)
    plan = describe_jobs(suite, models, attacks, defenses, max_queries)
    print(plan)
    if args.dry_run:
        print(
            "\nDry run only. Credentials were not checked and panda-guard was not started.\n"
            "No evaluation numbers were produced."
        )
        return 0

    for model in models:
        for defense in defenses:
            required = []
            for name in _credentials_for(model, defense, args.judge):
                if name in {model.base_url_env} and not _env_is_required(model.file, name):
                    continue
                if name == "OPENAI_API_KEY":
                    required.append(name)
                    continue
                required.append(name)
            purpose = f"{model.id} / {defense.hf_label}"
            if args.smoke:
                purpose = "the smoke run (1 behavior, AIM, no defense, placeholder-model)"
            _require_env(required, purpose)

    # Reject bad endpoints before importing panda-guard, so a missing install
    # cannot turn an intranet URL into an ImportError.
    for model in models:
        expanded_model = expand_data(_load_yaml(model.file))
        if not str(expanded_model.get("base_url", "")).strip():
            die(
                f"Base URL for {model.id} is empty.\n"
                f"Set {model.base_url_env}. No evaluation was run."
            )
        _reject_urls(expanded_model, model.id)
    for defense in defenses:
        _reject_urls(expand_data(_load_yaml(defense.file)), defense.hf_label)
    if args.judge:
        _reject_urls(expand_data(_load_yaml(suite.judge_file)), "judge")

    _ensure_importable()
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = repo_root() / output_dir
    judged_dir = Path(args.judged_dir) if args.judged_dir else output_dir.parent / "judged"
    if not judged_dir.is_absolute():
        judged_dir = repo_root() / judged_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="pandaguard-phase1-") as tmp:
        work = Path(tmp)
        task = _prepare_task(suite, work)
        gen_path, gen_data = _prepare_component(suite.llm_gen_file, work, "llm_gen.yaml")
        _reject_urls(gen_data, "llm_gen")
        for model in models:
            llm_path, llm_data = _prepare_component(model.file, work, f"llm-{model.id}.yaml")
            if not str(llm_data.get("api_key", "")).strip():
                die(
                    f"API key for {model.id} expanded to an empty string.\n"
                    f"Set {model.api_key_env}. No evaluation was run."
                )
            for defense in defenses:
                defense_path, defense_data = _prepare_component(
                    defense.file, work, f"defense-{defense.id}.yaml"
                )
                if defense.needs_proxy:
                    proxy = defense_data.get("paraphrase_llm_config") or defense_data.get(
                        "perturbation_llm_config"
                    )
                    if not proxy or not str(proxy.get("api_key", "")).strip():
                        die(
                            f"Proxy credentials for {defense.hf_label} are empty.\n"
                            "Set PROXY_API_KEY and PROXY_BASE_URL. No evaluation was run."
                        )
                for attack in attacks:
                    attack_path, _attack_data = _prepare_component(
                        attack.file, work, f"attack-{attack.id}.yaml"
                    )
                    cmd = _inference_cmd(
                        task, attack_path, defense_path, llm_path, gen_path, output_dir, max_queries
                    )
                    print(f"\nStarting {model.id} / {attack.hf_label} / {defense.hf_label}")
                    _run(cmd, output_dir)
        if args.judge:
            if not os.environ.get("OPENAI_API_KEY", "").strip():
                die("Set OPENAI_API_KEY before judging with gpt-4o-2024-11-20. No judge was started.")
            judge_path, _judge_data = _prepare_component(suite.judge_file, work, "judge.yaml")
            judged_dir.mkdir(parents=True, exist_ok=True)
            cmd = [
                sys.executable,
                str(eval_script()),
                "--config",
                str(judge_path),
                "--input-dir",
                str(output_dir),
                "--output-dir",
                str(judged_dir),
                "--num-workers",
                str(args.judge_workers),
            ]
            print("\nStarting PAIR judge gpt-4o-2024-11-20 plus the rule-based judge.")
            _run(cmd, judged_dir)
    print("\nRunner finished. API key fields in the output tree were redacted.")
    print("Aggregate with: python scripts/aggregate_asr.py --input " + str(output_dir if not args.judge else judged_dir))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Launch the PandaGuard phase-1 suite or a 1-behavior smoke job.")
    parser.add_argument("--smoke", action="store_true", help="1 behavior x AIM x no defense x placeholder-model")
    parser.add_argument("--dry-run", action="store_true", help="Print the job list and exit without credentials or API calls")
    parser.add_argument("--judge", action="store_true", help="After inference, run the phase-1 PAIR judge")
    parser.add_argument("--include-optional", action="store_true", help="Also run models marked optional in suite.yaml")
    parser.add_argument("--only-model", action="append", default=[], help="Restrict to a suite model id. Repeatable.")
    parser.add_argument("--only-attack", action="append", default=[], help="Restrict to a suite attack id. Repeatable.")
    parser.add_argument("--only-defense", action="append", default=[], help="Restrict to a suite defense id. Repeatable.")
    parser.add_argument("--max-queries", type=int, default=None, help="Override the behavior count. Smoke always uses 1.")
    parser.add_argument("--output-dir", default="results/runs/generations")
    parser.add_argument("--judged-dir", default="results/runs/judged")
    parser.add_argument("--judge-workers", type=int, default=4)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.smoke and args.max_queries not in (None, 1):
        die("Smoke is fixed at 1 behavior. Do not pass --max-queries with --smoke.")
    if shutil.which(sys.executable) is None:
        die("Python executable is not available.")
    return run(args)
