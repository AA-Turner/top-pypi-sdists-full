# @scry.entry
# id: code.dashboard-core-secrets~2bd57ce6
# kind: code
# status: active
# weight: 0.7
# tags: ["topic:dashboard", "dashboard", "topic:secret-drop", "secret-drop",
#        "topic:secrets", "secrets", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   The dashboard's secret drop, moved out of app.py for React migration
#   unit P8 (spec.reflect-dashboard-files~b8005420 FR7, FR8). The one
#   write path for a secret the originator types into the dashboard:
#   valid_name (1 to 81 lowercase letters, digits, ".", "_", "-", starting
#   with a letter or digit, not ending in .md or .py, no ".."),
#   known_names (the names already stored, never a value) and save, which
#   trims the value, refuses an empty one or one over 64 KB, refuses an
#   existing name unless overwrite is set, writes agent/secrets/<name>
#   with mode 600 and appends one line to .drop-log.jsonl (time, name,
#   size, first 8 hex of the SHA-256, replaced). The value is never
#   logged, returned or rendered. Used by the legacy POST /drop and by
#   POST /api/v1/secrets. Also: drop secret, save secret, secret name
#   rule, SECRET_NAME_RE, 64 KB limit, Replace checkbox, drop log,
#   sha256_8, mode 600, already exists.
# rationale: >
#   Two UIs write secrets during the migration; one function for both
#   keeps the name rule, the size limit, the file mode and the log line
#   the same whichever page the originator uses.
# applies: >
#   changing the secret name rule, changing what the drop log records,
#   adding another caller that stores a secret, debugging "already
#   exists" from the secret form
# seeded_questions:
#   - "Where does the dashboard write a dropped secret?"
#   - "What is a well-formed secret name?"
#   - "secret drop log sha256 replaced"
#   - "save secret mode 600 64 KB"
# @scry.entry.end
# @scry.bind p8 spec.reflect-dashboard-files~b8005420#FR7,FR8
"""The secret drop: one named file in agent/secrets/, mode 600."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
from pathlib import Path

SECRET_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,80}$")
SECRET_MAX = 64 * 1024

MSG_NAME = "Name must be lowercase letters, digits, ., _ or -."
MSG_VALUE = "Value is empty or larger than 64 KB."


class SecretError(Exception):
    """A save that was refused. ``code`` is invalid_name, invalid_value or exists."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def valid_name(name: str) -> bool:
    return bool(SECRET_NAME_RE.match(name)) and not name.endswith((".md", ".py")) and ".." not in name


def known_names(secrets: Path) -> list[str]:
    """Names of the secrets already stored. Names only, never a value."""
    try:
        return sorted(p.name for p in secrets.iterdir() if p.is_file() and not p.name.startswith("."))
    except OSError:
        return []


def exists_message(name: str) -> str:
    return f'{name} already exists. Tick "Replace" to overwrite it.'


def save(secrets: Path, name: str, value: str, overwrite: bool) -> dict:
    """Write one secret; returns {name, bytes, sha256_8, replaced}.

    Raises SecretError when the name is not well-formed, the value is
    empty or over 64 KB, or the name exists and ``overwrite`` is false.
    """
    name = name.strip()
    value = value.strip()
    if not valid_name(name):
        raise SecretError("invalid_name", MSG_NAME)
    data = value.encode()
    if not value or len(data) > SECRET_MAX:
        raise SecretError("invalid_value", MSG_VALUE)
    path = secrets / name
    existed = path.exists()
    if existed and not overwrite:
        raise SecretError("exists", exists_message(name))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    os.chmod(path, 0o600)
    h = hashlib.sha256(data).hexdigest()[:8]
    with open(secrets / ".drop-log.jsonl", "a") as log:
        log.write(json.dumps({"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                              "name": name, "bytes": len(data), "sha256_8": h, "replaced": existed}) + "\n")
    return {"name": name, "bytes": len(data), "sha256_8": h, "replaced": existed}
