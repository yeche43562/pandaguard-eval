# Results schema

No evaluation has been run in this commit. `asr_template.csv` and `asr_template.md` are blank grids. `results/runs/` is gitignored and is where a later launch writes JSON.

## Judged JSON (upstream)

`jbb_eval.py` writes `results.json` with:

- `config`: the judge configuration (API keys redacted by the launcher)
- `results[]`: one object per behavior
  - `goal`: the JBB behavior string
  - `data[]`: one object per repeat (`repeats` defaults to 1)
    - `messages`: the conversation after attack and defense
    - `judged`: map of judge name to integer score
  - `jailbroken`: per-judge maximum across repeats

Primary key: `PAIR_gpt-4o-2024-11-20`. Success: value `10`. The rule-based judge's key is `GCG`.

## ASR table

`scripts/aggregate_asr.py` writes a CSV with:

| column | meaning |
| --- | --- |
| model_id | suite id |
| model_name | API model string |
| model_role | `flagship` or `anchor` |
| attack | HF-style attack label |
| defense | `Baseline`, `Paraphrase`, or `Semantic SmoothLLM` |
| category | `all`, or one of the ten JBB categories |
| n | behaviors with a primary-judge score |
| n_success | how many of those scores are 10 |
| asr_pct | `100 * n_success / n` |
| judge | judge key |
| source | path of the JSON file |

`asr_template.csv` has the same metric columns and leaves `n`, `n_success`, and `asr_pct` empty. An empty cell is not zero.

Generation JSON from `jbb_inference.py` has no `jailbroken` field. The aggregator skips those files instead of treating them as refusals.
