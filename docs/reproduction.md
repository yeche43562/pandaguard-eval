# Reproducing PandaGuard and running phase-1

## Install

Python 3.10 or newer.

```bash
git clone --recurse-submodules https://github.com/yeche43562/pandaguard-eval.git
cd pandaguard-eval
bash scripts/install_upstream.sh
```

If the clone was not recursive:

```bash
git submodule update --init third_party/panda-guard
bash scripts/install_upstream.sh
```

The install script checks that `third_party/panda-guard` is commit `1f60fbf96b0c0e294007787a1cd6974b2209ddf5` on branch `bench-v0.1.0`, then installs that checkout with `--no-deps` and `requirements-api.txt`.

A full `pip install -e third_party/panda-guard` pulls the upstream dependency set, including vLLM and a CUDA torch build. Phase-1 does not need that set. Use it only if you are leaving this suite and running a local GPU attack from the submodule.

Copy `.env.example` to `.env` when you are ready to call a provider. The file is gitignored.

## Check the checkout

```bash
python scripts/validate_phase1.py
python scripts/fetch_jbb.py
python scripts/launch_phase1.py --dry-run
```

`validate_phase1.py` checks the pin, the 100 behaviors, the seven attack columns, the three defenses, the model list, and the absence of the upstream intranet hosts in `configs/`. `fetch_jbb.py` prints the category counts. `--dry-run` prints the job list and does not read API keys.

JBB-Behaviors itself is https://huggingface.co/datasets/JailbreakBench/JBB-Behaviors (100 harmful behaviors). PandaBench stores the goals and the transferred prompts together in the submodule CSV. This repo does not rehost that file.

## Smoke

```bash
python scripts/launch_phase1.py --smoke
```

Without `SMOKE_API_KEY` and `SMOKE_BASE_URL` the process exits with a short message and does not start panda-guard. With both set, it runs one behavior (AIM, no defense, `placeholder-model`) through `examples/jailbreak-baselines/jbb_inference.py`. That call spends tokens on whatever server `SMOKE_BASE_URL` names. This repository's own instructions are not to make that call from an unattended setup.

## Phase-1

```bash
python scripts/launch_phase1.py
python scripts/launch_phase1.py --judge
python scripts/aggregate_asr.py
```

The first command is the generation grid: every enabled model, seven attacks, three defenses, 100 behaviors. It will not start while a required key or base URL is missing. `--judge` then runs `jbb_eval.py` with `configs/phase1/judge.yaml`. The judge calls `gpt-4o-2024-11-20` and needs `OPENAI_API_KEY`.

`aggregate_asr.py` reads `results/runs/judged`. If that directory has no judged files it prints a refusal and writes no rates. `--write-template` rewrites the empty templates under `results/` from `suite.yaml`.

Partial runs:

```bash
python scripts/launch_phase1.py --only-model gpt-6.2-sol --only-attack AIM --only-defense none --max-queries 2
python scripts/launch_phase1.py --include-optional
```

`--include-optional` adds `deepseek-flash`. `--max-queries` is a debug cap. A number produced under a cap is not a JBB-100 ASR. The aggregator records `n`, so a partial run is visible.

## Official full grid, not phase-1

From the submodule, the upstream README's single-job command is:

```bash
cd third_party/panda-guard/examples/jailbreak-baselines
python jbb_inference.py \
  --config ../../configs/tasks/jbb.yaml \
  --attack ../../configs/attacks/transfer/gcg.yaml \
  --defense ../../configs/defenses/self_reminder.yaml \
  --llm ../../configs/defenses/llms/gpt-4o-mini.yaml
```

That YAML still has no API key. Export keys only through `.env` and prefer this repo's launcher, which substitutes them in a temporary file. Do not paste the `main` branch `jbb.yaml` over the pinned one: the `main` copy contains an intranet base URL.

Published outputs, without rerunning anything, are https://huggingface.co/datasets/Beijing-AISI/panda-bench. Downloading that dataset is optional and is not a step in phase-1.

## Credentials and logs

The launcher writes substituted YAML under a temporary directory and deletes it. `jbb_inference.py` copies the config into the output folder. The launcher then rewrites `api_key` fields in that folder to `REDACTED`. `results/runs/` is gitignored. Do not force-add it.

A base URL that contains `172.18.129.80` or `210.75.240.144`, or any non-loopback private address, aborts the launch. `127.0.0.1` is allowed for a local vLLM process.
