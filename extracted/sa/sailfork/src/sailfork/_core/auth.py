from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
from collections.abc import Mapping
from urllib.parse import urlsplit

DEFAULT_HOST = "https://sailfork.com"


def normalize_host(raw: str) -> str | None:
    text = raw.strip().rstrip("/")
    if not text:
        return None
    if "://" in text:
        candidate = text
    elif text.startswith(("localhost", "127.0.0.1")):
        candidate = f"http://{text}"
    else:
        candidate = f"https://{text}"
    try:
        parts = urlsplit(candidate)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    host = f"[{parts.hostname}]" if ":" in parts.hostname else parts.hostname
    return f"{parts.scheme}://{host}:{port}" if port else f"{parts.scheme}://{host}"


def env_host(env: Mapping[str, str] | None = None) -> str:
    """The only host `SAILFORK_TOKEN` is sent to, as `env_token_host` in crates/client/src/config.rs."""
    source = os.environ if env is None else env
    for name in ("SAILFORK_HOST", "SAILFORK_URL"):
        value = source.get(name, "")
        if value.strip():
            found = normalize_host(value)
            if found:
                return found
            break
    return DEFAULT_HOST


def _cli_token(host: str) -> str | None:
    binary = shutil.which("sailfork") or shutil.which("sf")
    if binary is None:
        return None
    try:
        done = subprocess.run(
            [binary, "auth", "token", "--host", host],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    token = done.stdout.strip()
    return token if done.returncode == 0 and token and "\n" not in token else None


def resolve_token(host: str, option: str | None, env: Mapping[str, str] | None = None) -> str | None:
    if option:
        return option
    source = os.environ if env is None else env
    token = source.get("SAILFORK_TOKEN", "").strip()
    if token and host == env_host(env):
        return token
    return _cli_token(host)


async def resolve_token_async(host: str, option: str | None) -> str | None:
    if option:
        return option
    return await asyncio.to_thread(resolve_token, host, option)
