# @scry.entry
# id: code.dashboard-profile-pictures~e4f353e3
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:luna", "luna", "topic:profile-picture", "profile-picture", "topic:settings", "settings", "scope:reflect-mcp"]
# summary: >
#   The Luna profile picture roster: roster() reads agent/profile-pictures/manifest.json in the instance, not in the code tree (so neither the wheel nor the code repo ships the XP pictures), find() gives a picture's file, saved_value() the id the user chose in the per-user settings store as profile.picture. An install without the folder has an empty roster. Also: profile picture roster, profile.picture setting, xp account pictures, roster manifest, saved profile picture.
# rationale: >
#   One place reads the roster for the setting entry and the picture route, so a picture that is not in the manifest can be neither saved nor served.
# applies: adding a picture to the roster, changing where the pictures are kept, reading a user's chosen picture
# seeded_questions:
#   - "Where does the dashboard read the Luna profile picture roster?"
#   - "Where is the chosen profile picture saved?"
# @scry.entry.end
"""The Luna profile picture roster: which pictures exist and which one a user chose.

The pictures are Microsoft's Windows XP account pictures. They live in
the instance's agent/profile-pictures/, never in the code tree, and are served
only to a signed-in user (api/profile_pictures.py). An install without that
folder has an empty roster, and the Profile picture setting is not listed.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from agent.dashboard import user_settings
from agent.dashboard.core.paths import PATHS

SETTING_ID = "profile.picture"
_ID = re.compile(r"[a-z0-9-]+")


def folder() -> Path:
    """The pictures are the instance's: the code repo is to become public."""
    return PATHS.root / "agent" / "profile-pictures"


def roster() -> list[dict]:
    """The pictures in manifest order: id, name and file; only those whose file is there."""
    pictures = folder()
    try:
        data = json.loads((pictures / "manifest.json").read_text())
    except (OSError, ValueError):
        return []
    out = []
    for p in data.get("pictures", []):
        pid, name, file = p.get("id"), p.get("name"), p.get("file")
        if (isinstance(pid, str) and _ID.fullmatch(pid) and isinstance(name, str)
                and isinstance(file, str) and (pictures / file).is_file()):
            out.append({"id": pid, "name": name, "file": file})
    return out


def find(picture_id: str) -> Path | None:
    for p in roster():
        if p["id"] == picture_id:
            return folder() / p["file"]
    return None


def saved_value(email: str) -> str | None:
    """The user's picture id, or None when none is chosen (or the saved one has left the roster)."""
    value = user_settings.get(PATHS.root, email).get(SETTING_ID)
    return value if isinstance(value, str) and find(value) else None
