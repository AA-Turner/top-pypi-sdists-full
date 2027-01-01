"""Client-side connection config (~/.cosmosforge/config.toml).

The CLI talks to the server through an SSH tunnel, so the config holds SSH
credentials rather than an HTTP URL.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import toml as tomllib

CONFIG_PATH = Path.home() / ".cosmosforge" / "config.toml"


@dataclass
class HostConfig:
    host: str
    user: str
    port: int
    token: str
    direct: bool = False


def load_config(
    host: str | None = None,
    user: str | None = None,
    port: int | None = None,
    token: str | None = None,
) -> HostConfig:
    from cosmosforge.client.local.settings import active, read
    if active.get():
        local = read()
        return HostConfig("127.0.0.1", "local", local["port"], local["token"], direct=True)
    cfg = {}
    if CONFIG_PATH.is_file():
        try:
            cfg = tomllib.loads(CONFIG_PATH.read_text())
        except (OSError, ValueError):
            cfg = {}
    host = host or cfg.get("host")
    user = user or cfg.get("user")
    port = port or os.environ.get("COSMOSFORGE_PORT") or cfg.get("port")
    token = token or cfg.get("token")
    if not (host and user and port):
        raise SystemExit(
            "No server configured. Run `cf init --host <host> --user <user>`, "
            "or point ~/.cosmosforge/config.toml at your server."
        )
    return HostConfig(host=host, user=user, port=int(port), token=token or "")
