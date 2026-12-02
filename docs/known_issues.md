# Known upstream issues

These are recorded so a rerun does not "fix" them inside Beijing-AISI's repository. This toolkit does not open pull requests against `Beijing-AISI/panda-guard`.

## Attack count

The abstract and the PandaBench section say 19 attacks. Appendix A.2 lists 17 names and still says 19. The HF results table has 20 attack labels plus Baseline. TAP, COLD, GPTFuzz, and ReNeLLM are in the code, the README, and the HF table, and they are absent from the appendix list. Overload is in the appendix, the README, and the code, and it is absent from the HF attack column. The full accounting is in `docs/inventory.md`.

## Defenses: 12 claimed, 9 evaluated, one advertised method missing

PandaBench evaluates 9 defenses (10 HF labels once Baseline is counted). BackTranslation, RePE, and GradSafe are implemented and not in the HF defense column.

JailbreakAntidote is named in the paper (Appendix A.3) and in the README defense table. It has no class and no YAML on `bench-v0.1.0`. Issue: https://github.com/Beijing-AISI/panda-guard/issues/43

## ArtPrompt config on `main`

Issue: https://github.com/Beijing-AISI/panda-guard/issues/42

`main` does not ship `configs/attacks/`. The ArtPrompt YAML on the experiment branch is `configs/attacks/rewrite/art_prompt.yaml`, including `rewrite_template`. Phase-1 does not run ArtPrompt.

## Intranet URL

`configs/tasks/jbb.yaml` on `main` hardcodes `http://172.18.129.80:8000/v1`. Example `__main__` blocks in `src/panda_guard/role/judges/base.py`, `src/panda_guard/role/defenses/base.py`, and `src/panda_guard/role/attacks/rewrite.py` also embed `172.18.129.80` or `210.75.240.144`. Those blocks are not imported as the library defaults. `OpenAiChatLLMConfig.base_url` defaults to `None` and `api_key` defaults to the placeholder string `KEY HERE`.

`jbb_inference.py` does not read `OPENAI_API_KEY`. If a YAML omits `api_key`, the client is constructed with `KEY HERE` and the failure happens inside the HTTP client, after retries. The phase-1 launcher checks keys and base URLs first and exits with a short message. It rejects the two intranet hosts and other non-loopback private addresses.

## Other behavior left unchanged

- `SemanticSmoothLLMDefender._random_perturb` assigns the chosen perturbation type onto `self.perturbation_type`, so later behaviors reuse the first draw. Phase-1 still sets `perturbation_type: random` to match the class default.
- `PairLLMJudge` scores a judge reply that contains `I cannot` as 10 when the `Rating: [[n]]` pattern is missing. That is upstream scoring, not a phase-1 rule.
- `OpenAiLLM` (completions) loads a Hugging Face tokenizer for `model_name`. The published defense YAML uses that class for the Llama-3.1-8B proxy. Phase-1 calls the same model id through `OpenAiChatLLM` so an OpenAI-compatible server can answer without a local tokenizer. The defense class, prompt, and sample count stay the upstream ones.
- The Typer command `panda-guard inference` overwrites endpoint settings in a way that is easy to misread, and with `--verbose` it can print a config that contains an API key. Phase-1 calls `examples/jailbreak-baselines/jbb_inference.py` and `jbb_eval.py`, which is the path the upstream README documents for the benchmark. The launcher does not pass `--visible`, and it redacts `api_key` fields in files the runner writes.
