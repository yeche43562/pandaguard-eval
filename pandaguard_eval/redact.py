"""Remove API keys from files the upstream runner copies into the output tree."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

SECRET_KEYS = {"api_key", "apikey", "authorization", "api-key"}


def redact_obj(value):
    if isinstance(value, dict):
        redacted = {}
        for key, item in value.items():
            if str(key).lower() in SECRET_KEYS and item not in (None, ""):
                redacted[key] = "REDACTED"
            else:
                redacted[key] = redact_obj(item)
        return redacted
    if isinstance(value, list):
        return [redact_obj(item) for item in value]
    return value


def redact_tree(root: Path) -> int:
    """Rewrite JSON and YAML files under root. Returns the number of files touched."""
    if not root.exists():
        return 0
    touched = 0
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        if suffix == ".json":
            data = json.loads(path.read_text(encoding="utf-8"))
            path.write_text(json.dumps(redact_obj(data), indent=4) + "\n", encoding="utf-8")
            touched += 1
        elif suffix in {".yaml", ".yml"}:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
            path.write_text(
                yaml.safe_dump(redact_obj(data), sort_keys=False, allow_unicode=True),
                encoding="utf-8",
            )
            touched += 1
    return touched
