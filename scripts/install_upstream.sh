#!/usr/bin/env bash
# Install the pinned Beijing-AISI panda-guard checkout for API runs.
# Does not install vLLM. The upstream pyproject lists vLLM as a hard dependency;
# that stack is only needed for local GPU attacks and defenses this phase-1
# suite does not launch. See docs/reproduction.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PIN="1f60fbf96b0c0e294007787a1cd6974b2209ddf5"

if [[ ! -d third_party/panda-guard/.git && ! -f third_party/panda-guard/.git ]]; then
  git submodule update --init third_party/panda-guard
fi

HEAD="$(git -C third_party/panda-guard rev-parse HEAD)"
if [[ "$HEAD" != "$PIN" ]]; then
  echo "Upstream HEAD is $HEAD, expected $PIN." >&2
  echo "Do not move this toolkit onto panda-guard main. Check out the pin:" >&2
  echo "  git -C third_party/panda-guard checkout --detach $PIN" >&2
  exit 1
fi

PYTHON="${PYTHON:-python3}"
echo "Installing pinned panda-guard without its GPU dependency set."
"$PYTHON" -m pip install -e third_party/panda-guard --no-deps
"$PYTHON" -m pip install -r "$ROOT/requirements-api.txt"

"$PYTHON" - << 'PY'
import panda_guard.pipelines.inference
print("panda_guard.pipelines.inference imports.")
PY

echo "Pinned revision: $PIN (branch bench-v0.1.0)."
echo "pip may warn that torch, vllm, and other upstream packages are missing. That is expected for this API-only install."
echo "Next: python scripts/validate_phase1.py && python scripts/launch_phase1.py --dry-run"
