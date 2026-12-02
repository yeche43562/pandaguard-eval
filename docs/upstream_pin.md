# Upstream pin

Official code: https://github.com/Beijing-AISI/panda-guard (MIT).

| | |
| --- | --- |
| Branch this toolkit tracks | `bench-v0.1.0` |
| Pinned commit | `1f60fbf96b0c0e294007787a1cd6974b2209ddf5` |
| Commit date | 2025-05-16 16:34 +0800 (`Update README.md`) |
| Submodule path | `third_party/panda-guard` |
| `main` at the time of writing | `2f8356624e78c7e8c84714c9cdd6fb205d343c05` (repository `pushed_at` 2026-03-23) |

`git submodule` records the commit, not a floating branch tip. `.gitmodules` names `bench-v0.1.0` so a later update is an explicit decision. Do not retarget the submodule at `main`.

## How `bench-v0.1.0` differs from `main`

`main` is the default branch and is not a complete experiment snapshot.

- `configs/` on `main` contains `configs/tasks/` and `configs/test.yaml`. The attack, defense, judge, and per-model YAML tree used for PandaBench is on `bench-v0.1.0` (`configs/attacks/`, `configs/defenses/`, `configs/judges/`, `examples/jailbreak-baselines/`).
- `configs/tasks/jbb.yaml` on `main` sets `base_url: "http://172.18.129.80:8000/v1"`. The same file on `bench-v0.1.0` does not set `base_url`. This toolkit never copies that address into its configs. The launcher rejects it if a user puts it in the environment.
- Issue [#42](https://github.com/Beijing-AISI/panda-guard/issues/42) asks for the ArtPrompt config on `main`. On `bench-v0.1.0` the live config is `configs/attacks/rewrite/art_prompt.yaml`. Phase-1 does not run ArtPrompt.
- The README on `bench-v0.1.0` tells readers to switch to that branch to rerun experiments, and to use `examples/jailbreak-baselines/jbb_inference.py` rather than only the `panda-guard` Typer commands.

The published grid was produced by transferring prompts out of `data/jbb_expanded.csv` (100 rows) through `TransferAttacker`, then judging. `examples/jailbreak-baselines/run_all_inference.py` defaults `--attack` to `configs/attacks/transfer`.

## What is not vendored

The submodule is the dependency. This repository does not copy `src/panda_guard/`, the attack prompt CSV, or the upstream license file into its own tree. `scripts/install_upstream.sh` checks the pin and installs the checkout.
