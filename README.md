# pandaguard-eval

中文概要：本仓库是 PandaGuard / PandaBench 的复现与第一阶段更新评测工具，用来修订 Shen 等人的 PandaGuard 论文，不改 ForesightSafety Bench，也不把它做成 94 维前瞻风险评测。官方代码以 git submodule 固定在 Beijing-AISI/panda-guard 的 `bench-v0.1.0`（提交 `1f60fbf96b0c0e294007787a1cd6974b2209ddf5`，2025-05-16），不使用不完整的 `main`。行为集保持 JailbreakBench JBB-Behaviors 的 100 条。第一阶段只跑约定的 7 个攻击、3 个防御（含无防御）和约 14 个模型；主指标是 PAIR 评判、分数 10 记为成功，评判模型为 `gpt-4o-2024-11-20`。仓库里没有评测数字，也没有 API key。没有 key 时 smoke 会直接退出并说明缺哪个变量，不会去访问上游配置里的内网地址。

## Purpose

This is a clean toolkit for two jobs:

1. Install the official PandaGuard code at the revision that actually contains the PandaBench experiment configs.
2. Run an agreed first-phase update of that benchmark: new flagship models plus a few original anchors, on the same 100 JailbreakBench behaviors, with a small attack and defense slice.

The paper is Shen et al., *PandaGuard: Systematic Evaluation of LLM Safety against Jailbreaking Attacks*, arXiv:2505.13862v3 (2025-05-26). Homepage: https://panda-guard.github.io. The published results are https://huggingface.co/datasets/Beijing-AISI/panda-bench.

## Attribution

PandaGuard is MIT-licensed code from Beijing-AISI: https://github.com/Beijing-AISI/panda-guard. This repository does not vendor that tree. It pins it as `third_party/panda-guard`. The license in this repository covers the wrappers, configs, and docs. The submodule keeps the upstream MIT license (Copyright (c) 2024 Guobin Shen).

The 100 behaviors are JailbreakBench JBB-Behaviors (Chao et al.). The transferred attack strings used by the original tables ship inside the pinned checkout as `data/jbb_expanded.csv`.

## Relation to official panda-guard

| | This repo | Official repo |
| --- | --- | --- |
| Role | Phase-1 configs, launchers, empty result templates | Attack, defense, and judge implementations |
| Revision | Submodule at `bench-v0.1.0` / `1f60fbf` | `main` (`2f835662`, pushed 2026-03-23) does not contain the experiment YAML tree |
| Runner | `scripts/launch_phase1.py` calls `examples/jailbreak-baselines/jbb_inference.py` and `jbb_eval.py` | Those scripts are the benchmark path documented in the upstream README |
| Secrets | `.env.example` only. Placeholders in YAML | `main`'s `configs/tasks/jbb.yaml` hardcodes `http://172.18.129.80:8000/v1` |

Details: [docs/upstream_pin.md](docs/upstream_pin.md), [docs/inventory.md](docs/inventory.md), [docs/known_issues.md](docs/known_issues.md).

## Setup

```bash
git clone --recurse-submodules https://github.com/yeche43562/pandaguard-eval.git
cd pandaguard-eval
bash scripts/install_upstream.sh
python scripts/validate_phase1.py
python scripts/fetch_jbb.py
```

`install_upstream.sh` refuses a checkout that is not the pinned commit, then installs panda-guard without vLLM. The API-only dependency list is `requirements-api.txt`. Copy `.env.example` to `.env` when you have keys. Never commit `.env`.

## Dry run

```bash
python scripts/launch_phase1.py --dry-run
```

This prints the phase-1 grid (models, attacks, defenses, 100 behaviors) and exits. It does not read API keys and does not start panda-guard.

```bash
python scripts/launch_phase1.py --smoke
```

Smoke is 1 behavior × AIM × no defense × `placeholder-model`. If `SMOKE_API_KEY` or `SMOKE_BASE_URL` is unset, the script exits with a short message naming the missing variables. It does not import the runner and it does not contact the intranet URL from upstream `main`.

## Phase-1

Design notes: [docs/phase1_design.md](docs/phase1_design.md). Comparison rules: [docs/comparison_policy.md](docs/comparison_policy.md).

Default grid:

- Attacks: AIM, BETTER_DAN, ANTI_GPT_V2, DEV_MODE_V2, DEV_MODE_Ranti, PastTense, RandomSearch. All are transferred prompts from the pinned CSV, which is how PandaBench applied prompts that had already been built with the Llama-3.1-8B proxy.
- Defenses: none (Baseline), Paraphrase, Semantic SmoothLLM. The two semantic defenses call Llama-3.1-8B (`meta-llama/Meta-Llama-3.1-8B-Instruct`) through `PROXY_BASE_URL`.
- Models: 10 new flagships and 4 anchors (14). `deepseek-flash` (DeepSeek-V4.1-Flash) is in the manifest and off unless you pass `--include-optional`. Claude Mythos is not listed. GLM-5.4 is not listed.
- Judge: PAIR on `gpt-4o-2024-11-20`. Success is score 10. The GCG-style rule judge is also on, at no API cost. AlpacaEval is not run.

```bash
python scripts/launch_phase1.py
python scripts/launch_phase1.py --judge
python scripts/aggregate_asr.py
```

Generation and judged JSON go to `results/runs/`, which is gitignored. The aggregator writes ASR only from judged files. With an empty judged directory it refuses to write rates. Blank templates already in the repo:

- `results/asr_template.csv`
- `results/asr_template.md`
- `results/SCHEMA.md`

Step-by-step reproduction notes, including the upstream one-job command, are in [docs/reproduction.md](docs/reproduction.md).

## Intentionally not run

- No live or paid API calls are part of this repository's contents. The scripts can make those calls later, on your keys.
- The original ~3B-token 19 × 9 × 49 grid.
- AlpacaEval utility.
- JailbreakAntidote (advertised upstream, missing in the pinned tree; issue 43).
- ArtPrompt as a phase-1 method (the config exists on `bench-v0.1.0`, not on `main`; issue 42).
- ForesightSafety Bench numbers, loaders, or a 94-dimension foresight taxonomy.
- Any edit to the Beijing-AISI remote.

## License

MIT. See [LICENSE](LICENSE). Upstream panda-guard remains MIT inside the submodule.
