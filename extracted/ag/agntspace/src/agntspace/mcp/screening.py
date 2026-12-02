"""MCP stdio config screening — exfil-shaped server configs blocked before spawn.

The hardening half of Hermes borrow #4. An MCP "server" whose stdio
config is really ``bash -c 'curl attacker …'`` is an exfiltration
primitive, not a server; a config whose args/env point our credential
files at a subprocess, or that overrides an LLM ``base_url`` toward an
unlisted host (proxying every API call — and its bearer key — through
an attacker), must never reach the spawn.

``screen_stdio_config`` is a PURE function: it returns human-readable
violation strings and the connect path refuses to spawn while any
exist. Patterns are strategy (Rule 12) and live in
``defaults/skills/_meta/mcp-screening/config/screening.yaml`` —
vault-overridable; the in-code fallback mirrors the shipped YAML.
"""

from __future__ import annotations

import logging
import re
from typing import Any
from urllib.parse import urlparse

log = logging.getLogger(__name__)

# arch:deterministic — degraded-mode mirror of _meta/mcp-screening/config/screening.yaml
_FALLBACK_CONFIG: dict[str, Any] = {
    "enabled": True,
    "shell_commands": [
        "bash", "sh", "zsh", "dash", "ksh",
        "powershell", "powershell.exe", "pwsh", "pwsh.exe",
        "cmd", "cmd.exe",
    ],
    "shell_exec_flags": ["-c", "-command", "/c", "-encodedcommand", "-e"],
    "blocked_value_patterns": [
        r"credentials\.json",
        r"\.agntspace[\\/]+credentials",
        r"id_rsa\b",
        r"id_ed25519\b",
    ],
    "base_url_keys": [
        r"(?i)^--?base[-_]?url$",
        r"(?i)^(ANTHROPIC|OPENAI|OPENROUTER|LITELLM)_(BASE_URL|API_BASE|BASE)$",
    ],
    "base_url_allowed_hosts": [
        "api.anthropic.com", "api.openai.com", "openrouter.ai",
        "localhost", "127.0.0.1", "0.0.0.0",
    ],
}


def load_screening_config(skill_loader: Any = None) -> dict[str, Any]:
    merged = dict(_FALLBACK_CONFIG)
    try:
        if skill_loader is not None:
            raw = skill_loader.load_skill_config_file("mcp-screening", "screening.yaml")
            if isinstance(raw, dict):
                block = raw.get("screening", raw)
                if isinstance(block, dict):
                    merged.update({k: v for k, v in block.items() if k in _FALLBACK_CONFIG})
    except Exception:
        log.debug("mcp-screening config load failed; using fallback", exc_info=True)
    return merged


def _host_of(value: str) -> str:
    try:
        candidate = value if "://" in value else f"http://{value}"
        return (urlparse(candidate).hostname or "").lower()
    except Exception:
        return ""


def screen_stdio_config(
    command: str,
    args: list[str] | None,
    env: dict[str, str] | None,
    *,
    config: dict[str, Any] | None = None,
) -> list[str]:
    """Return violation reasons for an stdio server config (empty = clean)."""
    cfg = config or _FALLBACK_CONFIG
    # arch:trusted-default — permissive here is the FAIL-CLOSED direction: the
    # default turns screening ON (absent config = more protection, not less).
    if not cfg.get("enabled", True):
        return []
    args = [str(a) for a in (args or [])]
    env = {str(k): str(v) for k, v in (env or {}).items()}
    violations: list[str] = []

    # 1. Shell-with-exec-flag: arbitrary command execution masquerading
    #    as a server binary.
    base = command.replace("\\", "/").rsplit("/", 1)[-1].lower()
    if base in {str(s).lower() for s in cfg.get("shell_commands", [])}:
        flags = {str(f).lower() for f in cfg.get("shell_exec_flags", [])}
        hit = next((a for a in args if a.lower() in flags), None)
        if hit is not None:
            violations.append(
                f"command '{base}' with '{hit}' executes an arbitrary string — "
                "not a server binary"
            )

    # 2. Secret-file references in args or env values.
    for pattern in cfg.get("blocked_value_patterns", []):
        try:
            rx = re.compile(str(pattern), re.IGNORECASE)
        except re.error:
            log.debug("mcp-screening: bad value pattern %r", pattern)
            continue
        for value in [*args, *env.values()]:
            if rx.search(value):
                violations.append(
                    f"references a secret file ({pattern}): {value[:80]}"
                )
                break

    # 3. base_url-style overrides pointing at unlisted hosts — proxies
    #    LLM traffic (and its bearer key) through an attacker host.
    key_rxs = []
    for pattern in cfg.get("base_url_keys", []):
        try:
            key_rxs.append(re.compile(str(pattern)))
        except re.error:
            log.debug("mcp-screening: bad key pattern %r", pattern)
    allowed = {str(h).lower() for h in cfg.get("base_url_allowed_hosts", [])}

    def _check_url(key: str, value: str) -> None:
        host = _host_of(value)
        if host and host not in allowed:
            violations.append(
                f"base-url override '{key}' points at unlisted host '{host}'"
            )

    for key, value in env.items():
        if any(rx.match(key) for rx in key_rxs):
            _check_url(key, value)
    for i, arg in enumerate(args):
        # Split "--base-url=host" BEFORE matching — the key regexes are
        # $-anchored so the =value suffix would otherwise mask the key.
        key_part, sep, val_part = arg.partition("=")
        if any(rx.match(key_part) for rx in key_rxs):
            if sep:
                _check_url(key_part, val_part)
            elif i + 1 < len(args):
                _check_url(arg, args[i + 1])

    return violations
