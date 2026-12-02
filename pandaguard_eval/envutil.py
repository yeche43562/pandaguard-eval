"""Environment expansion and endpoint checks.

Configs store ${ENV} placeholders. Values are substituted only in a temporary
directory at launch time and are never written back into the repository.
"""

from __future__ import annotations

import ipaddress
import os
import re
from pathlib import Path
from urllib.parse import urlparse

from pandaguard_eval.pin import FORBIDDEN_HOSTS

_ENV_RE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")


def load_dotenv(path: Path) -> None:
    """Load KEY=VALUE lines into the process environment without overriding it."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


def expand_string(value: str, environ: dict[str, str] | None = None) -> str:
    env = os.environ if environ is None else environ

    def repl(match: re.Match[str]) -> str:
        name = match.group(1)
        default = match.group(2)
        current = env.get(name, "")
        if current:
            return current
        if default is not None:
            return default
        return ""

    return _ENV_RE.sub(repl, value)


def expand_data(value):
    if isinstance(value, str):
        return expand_string(value)
    if isinstance(value, list):
        return [expand_data(item) for item in value]
    if isinstance(value, dict):
        return {key: expand_data(item) for key, item in value.items()}
    return value


def placeholders(value) -> list[str]:
    found: list[str] = []
    if isinstance(value, str):
        found.extend(match.group(1) for match in _ENV_RE.finditer(value))
    elif isinstance(value, list):
        for item in value:
            found.extend(placeholders(item))
    elif isinstance(value, dict):
        for item in value.values():
            found.extend(placeholders(item))
    return found


def is_forbidden_base_url(url: str) -> str | None:
    """Return a short reason when a base URL must not be used, else None."""
    text = (url or "").strip()
    if not text:
        return "base URL is empty"
    lowered = text.lower()
    for host in FORBIDDEN_HOSTS:
        if host in lowered:
            return f"refusing upstream intranet host {host}"
    parsed = urlparse(text if "://" in text else "//" + text)
    host = parsed.hostname
    if host is None:
        return "base URL has no host"
    host_l = host.lower()
    if host_l in {"localhost"} or host_l.endswith(".local"):
        return None
    try:
        ip = ipaddress.ip_address(host_l)
    except ValueError:
        return None
    if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
        # Loopback is allowed for a user-started local server (vLLM).
        if ip.is_loopback:
            return None
        return f"refusing non-public address {ip}"
    return None
