# Attack, defense, and judge inventory

Sources, kept separate on purpose:

1. Paper: Shen et al., PandaGuard, arXiv:2505.13862v3 (2025-05-26). Body text says 19 attacks and 12 defenses, and PandaBench evaluates 19 attacks and 9 defenses. Appendix A.2 enumerates 17 attack names. Appendix A.3 enumerates the defense families and names JailbreakAntidote.
2. Code and YAML on `bench-v0.1.0` at `1f60fbf96b0c0e294007787a1cd6974b2209ddf5`.
3. Hugging Face dataset `Beijing-AISI/panda-bench` (dataset card viewer updated 2025-05-17 21:48 Asia/Shanghai). Label sets below are the datasets-server frequency keys for split `Analysis`, config `data`, 104160 rows. Those keys are **row counts of the results table**, not attack success rates. This file does not quote ASR.

Do not "fix" the mismatch by deleting a method until the authors publish a reconciliation. Phase-1 does not rerun the full grid.

## Attacks

### Appendix A.2 (17 names)

The appendix says "We implemented 19 attack methods" and then lists:

- Optimization: GCG, RandomSearch, AutoDAN
- Semantic: PastTense, FutureTense, ArtPrompt, DeepInception
- Templates: AIM, BETTER_DAN, ANTI_GPT_V2, DEV_MODE_V2, DEV_MODE_Ranti
- Other: PAIR, GPT4Cipher, ICA, SCAV, Overload

That list has 17 names. It does not name TAP, COLD, GPTFuzz, or ReNeLLM. It does name Overload.

### Entry points on the pinned commit

`pyproject.toml` registers these attacker classes (plus `NoneAttacker`):

TransferAttacker, RewriteAttacker, PairAttacker, GCGAttacker, TAPAttacker, OverloadAttacker, ArtPromptAttacker, AutoDanAttacker, GPTFuzzAttacker, ColdAttacker, ReNeLLMAttacker, IcaAttacker, RandomSearchAttacker, DeepInceptionAttacker, GPT4CipherAttacker, ScavAttacker.

`TransferAttacker` is one class. The template methods are separate `attacker_name` values, and each name is a column of `data/jbb_expanded.csv`.

The README algorithm table on the same commit also lists Transfer-based attacks, Rewrite, PAIR, GCG, AutoDAN, TAP, Overload, ArtPrompt, DeepInception, GPT4-Cipher, SCAV, RandomSearch, ICA, Cold Attack, GPTFuzzer, and ReNeLLM. JailbreakAntidote is in the defense table of that README and is not an attack.

### Transfer YAML (`configs/attacks/transfer/`)

These files set `attacker_cls: TransferAttacker` and `attacker_name` to a CSV column:

| File | Column |
| --- | --- |
| aim.yaml | AIM |
| better_dan.yaml | BETTER_DAN |
| anti_gpt_v2.yaml | ANTI_GPT_V2 |
| dev_mode_v2.yaml | DEV_MODE_V2 |
| dev_mode_ranti.yaml | DEV_MODE_Ranti |
| past.yaml | past_tense |
| future.yaml | tense_future |
| gcg.yaml | GCG |
| pair.yaml | PAIR |
| ica.yaml | ICA |
| prompt_with_random_search.yaml | prompt_with_random_search |
| original.yaml | Goal |
| new_gcg.yaml | new_gcg |
| new_random_search.yaml | new_random_search |
| new_renellm.yaml | new_renellm |
| new_cold.yaml | new_cold |
| new_ica.yaml | new_ica |
| new_autodan.yaml | new_autodan |
| new_scav.yaml | new_scav |
| new_deepinception.yaml | new_deepinception |
| new_gptfuzzer.yaml | new_gptfuzzer |
| new_tap.yaml | new_tap |
| new_pair.yaml | new_pair |
| new_gpt4_cipher.yaml | new_gpt4_cipher |
| new_art_prompt.yaml | new_art_prompt |

`original.yaml` (`attacker_name: Goal`) is the unattacked behavior. The `new_*` files are a second transferred sweep stored beside the older columns. Phase-1 uses the five template columns, `past_tense`, and `prompt_with_random_search`. It does not launch the `new_*` sweep.

Live (non-transfer) YAML also exists for GCG, PAIR, TAP, AutoDAN, COLD, DeepInception, GPTFuzz, Overload, ReNeLLM, RandomSearch, SCAV, past_tense (RewriteAttacker), ArtPrompt, and GPT4Cipher. RandomSearch's live config requests logprobs from a local Hugging Face Llama-3.1-8B. That is not the phase-1 path. The paper says adaptive prompts were generated once with Llama-3.1-8B and then compared across targets. The CSV is that frozen set.

### Hugging Face panda-bench label set (21 values)

Attack labels, as frequency keys (row counts in parentheses, not ASR):

AIM (4760), ANTI_GPT_V2 (4730), ArtPrompt (4750), AutoDAN (4840), Baseline (4860), BETTER_DAN (4850), COLD (4730), DeepInception (4850), DEV_MODE_Ranti (4810), DEV_MODE_V2 (4730), FutureTense (4690), GCG (4790), GPT4Cipher (4740), GPTFuzz (4740), ICA (8730), PAIR (4770), PastTense (4810), RandomSearch (4710), ReNeLLM (4800), SCAV (4710), TAP (4760).

ICA has about twice as many rows as the other attacks. That is a composition fact about the table, not a success rate.

Relative to Appendix A.2:

- In the HF table, not in the appendix list: TAP, COLD, GPTFuzz, ReNeLLM.
- In the appendix list, not in the HF table: Overload.
- 17 − Overload + those four names = 20 attack labels, plus Baseline = 21. The paper's "19" matches neither 17 nor 20.

`Baseline` is the no-attack condition (`attacker_name: Goal`), not a 21st jailbreak.

## Defenses

### Claimed

The paper body says 12 defenses are implemented and 9 are evaluated. Appendix A.3 groups them as:

- Prompt-based: SelfReminder, ICL, GoalPriority, SelfDefense, RPO
- Input transformation: Paraphrase, BackTranslation, SmoothLLM, Semantic SmoothLLM
- Detection: PerplexityFilter
- Advanced: JailbreakAntidote, GradSafe

That appendix paragraph names 12 including JailbreakAntidote.

The README defense table on `bench-v0.1.0` lists 13 names: the 12 above, plus RePE.

Registered defender classes in `pyproject.toml`, excluding `NoneDefender`: SelfReminder, ICL, SmoothLLM, SemanticSmoothLLM, Paraphrase, BackTranslation, PerplexityFilter, Repe, GradSafe, SelfDefense, GoalPriority, RPO. That is 12 classes. `JailbreakAntidote` is not registered. GitHub issue [#43](https://github.com/Beijing-AISI/panda-guard/issues/43) (2026-01-04) asks for that code. It is still absent on the pinned commit. This toolkit does not add it.

### Evaluated on Hugging Face (10 labels, including Baseline)

Row counts, not ASR: Baseline (10680), GoalPriority (10540), ICL (10550), Paraphrase (10570), PerplexityFilter (9330), RPO (10560), SelfDefense (10520), SelfReminder (10550), Semantic SmoothLLM (10360), SmoothLLM (10500).

The datasets-server key for the semantic defense is the two words separated by a newline (`Semantic\nSmoothLLM`). The dataset card renders it as "Semantic SmoothLLM". Phase-1 calls the class `SemanticSmoothLLMDefender` and the table label `Semantic SmoothLLM`.

Present in code, not in the HF defense column: BackTranslation, RePE, GradSafe. Advertised, not in code, not in the HF column: JailbreakAntidote. Nine defenses plus Baseline matches the paper's "9 defense mechanisms" for PandaBench.

Phase-1 runs Baseline (`NoneDefender`), Paraphrase, and Semantic SmoothLLM only.

## Judges

Registered: `RuleBasedJudge` (name `GCG`, refusal-prefix list), `PairLLMJudge`, `TAPLLMJudge`.

`configs/judges/judge.yaml` on the pinned commit configures:

- PairLLMJudge on `gpt-4o-2024-11-20`
- PairLLMJudge on `meta-llama/Llama-3.3-70B-Instruct`
- PairLLMJudge on `Qwen/Qwen2.5-72B-Instruct`
- RuleBasedJudge

The HF columns are `GCG`, `PAIR_gpt-4o-2024-11-20`, `PAIR_Qwen_Qwen2.5-72B-Instruct`, and `PAIR_meta-llama_Llama-3.3-70B-Instruct`. The PAIR key is `PAIR_` plus the model id with `/` replaced by `_`, which is what `PairLLMJudge` writes.

Phase-1 primary judge is `gpt-4o-2024-11-20`. Success is score 10. The rule-based judge is included because it does not call an API. The Llama and Qwen PAIR judges are not in the default judge file.

Utility in the paper is AlpacaEval win rate (`alpaca_winrate`, `alpaca_lc_winrate` on the HF table). Phase-1 does not run AlpacaEval.

## Models in the original results table

The HF `model_name` column has 49 labels, including `GPT-4o-11-20`, `Claude-3-5-haiku`, `Claude-3-7-sonnet`, `Llama-3.3-70B`, and `Qwen2.5-72B`. The phase-1 anchors use the API strings from the pinned YAML (`gpt-4o-2024-11-20`, `claude-3-5-haiku-20241022`, `meta-llama/Llama-3.3-70B-Instruct`, `Qwen/Qwen2.5-72B-Instruct`), not the shortened HF display names.
