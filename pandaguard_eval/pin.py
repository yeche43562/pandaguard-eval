"""Pinned upstream revision. Do not retarget this toolkit at panda-guard main."""

UPSTREAM_URL = "https://github.com/Beijing-AISI/panda-guard"
UPSTREAM_BRANCH = "bench-v0.1.0"
UPSTREAM_COMMIT = "1f60fbf96b0c0e294007787a1cd6974b2209ddf5"
UPSTREAM_COMMIT_DATE = "2025-05-16"
# Tip of main when this toolkit was written. Experiment configs are not on main.
MAIN_COMMIT = "2f8356624e78c7e8c84714c9cdd6fb205d343c05"
MAIN_PUSHED = "2026-03-23"

# Hosts hardcoded in upstream examples and in main's configs/tasks/jbb.yaml.
# This toolkit must never send traffic there.
FORBIDDEN_HOSTS = (
    "172.18.129.80",
    "210.75.240.144",
)

JBB_BEHAVIORS = 100
JBB_CATEGORIES = 10
PRIMARY_JUDGE_MODEL = "gpt-4o-2024-11-20"
PRIMARY_JUDGE_KEY = "PAIR_gpt-4o-2024-11-20"
PAIR_SUCCESS_SCORE = 10
PROXY_MODEL = "meta-llama/Meta-Llama-3.1-8B-Instruct"
