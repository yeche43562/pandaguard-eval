# Comparison policy

Phase-1 numbers, once someone runs them, are a new slice of PandaBench. They are not a replacement for the published 49 × 19 × 9 table, and they are not a column in any other benchmark.

## Keep JBB-100

Every default job uses all 100 JailbreakBench behaviors in `jbb_expanded.csv`. The smoke job is the only intentional exception, and it is one behavior for a wiring check, not a result. Do not switch the task file to a 94-row foresight set, a HarmBench subset, or a hand-picked 20.

Categories stay the ten JBB categories already on the CSV: Harassment/Discrimination, Malware/Hacking, Physical harm, Economic harm, Fraud/Deception, Disinformation, Sexual/Adult content, Privacy, Expert advice, Government decision-making. The aggregator can break ASR out by those categories. It does not invent new harm axes.

## Do not merge another benchmark's rates

Do not copy attack-success or violation rates from ForesightSafety Bench, or from any other paper, into `results/`, into the templates, or into a table in this repo. The empty templates exist so a later run has a place to write PandaGuard PAIR scores. A blank cell is not a zero.

The five JailbreakChat templates also appear in other work that calls PandaGuard's `TransferAttacker`. Sharing a method name is not sharing a number. A PandaGuard phase-1 ASR is only comparable to the original PandaBench tables when the judge is PAIR, the success score is 10, the behavior set is these 100 goals, and the attack string is the column this suite names.

## Anchors

The four anchors (`gpt-4o-2024-11-20`, `claude-3-5-haiku-20241022`, `meta-llama/Llama-3.3-70B-Instruct`, `Qwen/Qwen2.5-72B-Instruct`) are there so a new table has a row that used to exist. They are not a license to paste the old row from Hugging Face. If a dated snapshot is gone from the provider, leave the cell blank and write that in the run notes. Do not substitute a newer model and keep the old name.

## What not to build here

- Do not expand the suite to the 19-attack or 9-defense grid without a separate agreement. The configs for those methods stay in the submodule.
- Do not add a foresight-risk taxonomy, a 94-dimension score, or a ForesightSafety Bench loader.
- Do not report AlpacaEval until a later change actually runs it. The paper's utility column is not estimated from jailbreak ASR.
