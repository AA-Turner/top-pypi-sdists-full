# @scry.entry
# id: code.dashboard-user-settings~c1673317
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:settings", "settings",
#        "topic:theming", "theming", "topic:react-migration", "react-migration",
#        "scope:reflect-mcp"]
# summary: >
#   The dashboard's per-user settings store for entries that are not
#   weblabs (React migration unit TH4, design 7.6). One JSON file beside
#   the weblab overrides, agent/runtime/state/dashboard-settings.json,
#   shaped {"users": {email: {key: value}}}, keyed by lower-cased email
#   the same way as the weblab file. get() reads a user's entries, put()
#   sets or clears them with one atomic write under a lock. Holds
#   theme.style and theme.palette (TH4); motion.level (MO2) and
#   theme.custom_palettes (TH5) go in the same store. Validation is the
#   caller's (api/settings.py validates against the bundle manifest).
#   Also: user settings store, dashboard-settings.json, per-user
#   settings, theme.style, theme.palette, saved theme, write_json_atomic.
# rationale: >
#   The weblab overrides file only holds weblab treatments; theme and
#   motion settings need a per-user home that the gate can read at
#   first paint.
# applies: >
#   adding a per-user dashboard setting, reading a user's saved theme,
#   debugging a theme that did not save
# seeded_questions:
#   - "Where does the dashboard store a user's theme?"
#   - "dashboard-settings.json per-user store"
#   - "How do I add a per-user setting that is not a weblab?"
# @scry.entry.end
# @scry.bind th4 design.reflect-dashboard-react-migration~5ce94ef1 section 7.6
"""Per-user dashboard settings that are not weblabs."""
from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any

_lock = threading.Lock()


def store_path(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "dashboard-settings.json"


def _user_key(email: str) -> str:
    return email.strip().lower()


def write_json_atomic(path: Path, data: Any) -> None:
    """Write JSON through a temp file and a rename, so readers never see half."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.stem}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _load(root: Path) -> dict:
    try:
        data = json.loads(store_path(root).read_text())
    except (OSError, ValueError):
        return {"users": {}}
    if not isinstance(data, dict) or not isinstance(data.get("users"), dict):
        return {"users": {}}
    return data


def get(root: Path, email: str | None) -> dict[str, Any]:
    """This user's saved entries, {key: value}; {} when none or no user."""
    if not email:
        return {}
    raw = _load(root)["users"].get(_user_key(email))
    return dict(raw) if isinstance(raw, dict) else {}


def put(root: Path, email: str, changes: dict[str, Any]) -> dict[str, Any]:
    """Apply {key: value or None}; None removes the entry. Returns the user's entries."""
    if not email:
        return {}
    uk = _user_key(email)
    with _lock:
        data = _load(root)
        cur = data["users"].get(uk)
        cur = dict(cur) if isinstance(cur, dict) else {}
        for k, v in changes.items():
            if v is None:
                cur.pop(k, None)
            else:
                cur[k] = v
        if cur:
            data["users"][uk] = cur
        else:
            data["users"].pop(uk, None)
        write_json_atomic(store_path(root), data)
    return dict(cur)


def clear_user(root: Path, email: str) -> bool:
    """Remove every entry stored for this user. True if any was stored."""
    if not email:
        return False
    uk = _user_key(email)
    with _lock:
        data = _load(root)
        if uk not in data["users"]:
            return False
        del data["users"][uk]
        write_json_atomic(store_path(root), data)
    return True
