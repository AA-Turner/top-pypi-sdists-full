# @scry.entry
# id: code.dashboard-api-kit~ba22c905
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "feature:kit",
#        "kit", "kit-slots", "hexfan", "scope:reflect-mcp"]
# summary: >
#   GET and PUT /api/v1/kit: the signed-in user's Kit, the zap-icon phone
#   bar item that fans out into five slots on a hexagon. Kit is five
#   slots; a slot is null (empty, drawn as Add) or an entry: a page or a
#   track (label, href, icon key) or a category (label and five slots of
#   its own, nested up to 8 deep). Saved in the per-user settings store
#   (user_settings.py, key kit.slots), so every device the user signs in
#   on shows the same slots. PUT validates the whole tree and answers 422
#   with the reason for a bad one: wrong slot count, an href that is not a
#   path on this site, an empty or long label, too deep. A user who has
#   never saved a Kit gets DEFAULT_SLOTS (the originator's Kit, categories
#   Metrics, Files and Work); a saved Kit, even an empty one, is returned
#   as saved. Also: default kit, new user kit, DEFAULT_SLOTS, kit api,
#   kit slots, save kit, kit across devices, kit.slots, KitEntry, get_kit,
#   put_kit, fanout slots storage.
# rationale: >
#   The originator asked that Kit's slot assignments be saved on the box so
#   they match across devices (request f70f41b2, 2026-12-19).
# applies: >
#   reading or saving Kit slots, changing what a Kit entry can hold,
#   debugging a Kit that did not save
# seeded_questions:
#   - "Where are Kit slots saved?"
#   - "kit api kit.slots per-user"
#   - "Why did my Kit not save?"
#   - "What Kit does a new user get?"
#   - "kit default slots Metrics Files Work"
# @scry.entry.end
"""/api/v1/kit: the user's Kit slots, saved per user on the box."""
from __future__ import annotations

import re
from typing import Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ValidationError

from agent.dashboard import user_settings
from agent.dashboard.api.http import ApiError
from agent.dashboard.core.paths import PATHS

SETTING_ID = "kit.slots"
SLOTS = 5
MAX_DEPTH = 8
MAX_LABEL = 80
_ICON = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")


class KitEntry(BaseModel):
    kind: Literal["page", "track", "category"]
    label: str
    #: Pages and tracks: a path on this site, such as /inbox or /tracks/architect.
    href: Optional[str] = None
    #: A Lucide icon key the app knows (kebab case), such as "inbox".
    icon: Optional[str] = None
    #: Categories: five slots, each an entry or null.
    children: Optional[list[Optional["KitEntry"]]] = None


KitEntry.model_rebuild()


class Kit(BaseModel):
    slots: list[Optional[KitEntry]]


def _page(label: str, href: str, icon: str) -> dict:
    return {"kind": "page", "label": label, "href": href, "icon": icon}


def _category(label: str, children: list) -> dict:
    return {"kind": "category", "label": label, "icon": "folder", "children": children}


#: The Kit a user gets until they save their own: the originator's Kit of
#: 2026-12-19 (directive f61d1e1f), slot for slot, with its three
#: categories named Metrics, Files and Work.
DEFAULT_SLOTS: list = [
    _category("Metrics", [
        _page("Benchmarks", "/benchmarks", "benchmarks"),
        None,
        _page("Insights", "/insights", "insights"),
        _page("Analytics", "/analytics", "analytics"),
        None,
    ]),
    None,
    _category("Work", [
        _page("Wakes", "/wakes", "wakes"),
        _page("Commitments", "/commitments", "followups"),
        _page("Tracks", "/tracks", "tracks"),
        _page("Reports", "/reports", "reports"),
        _page("Channels", "/channels", "channels"),
    ]),
    _category("Files", [
        _page("Drops", "/files", "files"),
        _page("Drop secret", "/drop", "drop-secret"),
        None,
        None,
        _page("Explorer", "/fs", "fs"),
    ]),
    _page("Settings", "/settings", "settings"),
]


def default_kit() -> Kit:
    """A fresh copy of the default Kit, checked like a saved one."""
    kit = Kit.model_validate({"slots": DEFAULT_SLOTS})
    _check(kit.slots, 1, "Kit")
    return kit


def _check(slots: list[Optional[KitEntry]], depth: int, where: str) -> None:
    if len(slots) != SLOTS:
        raise ApiError(422, "invalid_value", f"{where} has {len(slots)} slots; Kit takes {SLOTS}.")
    if depth > MAX_DEPTH:
        raise ApiError(422, "invalid_value", f"Categories nest at most {MAX_DEPTH} deep.")
    for i, e in enumerate(slots):
        if e is None:
            continue
        at = f"{where}, slot {i + 1}"
        label = e.label.strip()
        if not label or len(label) > MAX_LABEL:
            raise ApiError(422, "invalid_value", f"{at}: a label takes 1 to {MAX_LABEL} characters.")
        if e.icon is not None and not _ICON.match(e.icon):
            raise ApiError(422, "invalid_value", f"{at}: {e.icon!r} is not an icon key.")
        if e.kind == "category":
            if e.href is not None or e.children is None:
                raise ApiError(422, "invalid_value", f"{at}: a category has slots and no href.")
            _check(e.children, depth + 1, f"{at} ({label})")
        else:
            href = e.href or ""
            if e.children is not None or not href.startswith("/") or href.startswith("//") or "\\" in href:
                raise ApiError(422, "invalid_value", f"{at}: a {e.kind} needs an href that is a path on this site.")


def load(email: str) -> Kit:
    """The user's saved Kit; the default Kit when none is saved or it no longer reads.

    A user who saved five empty slots keeps them: an empty Kit is saved as
    such, not as "nothing saved"."""
    raw = user_settings.get(PATHS.root, email).get(SETTING_ID)
    if not isinstance(raw, dict):
        return default_kit()
    try:
        kit = Kit.model_validate(raw)
        _check(kit.slots, 1, "Kit")
    except (ValidationError, ApiError):
        return default_kit()
    return kit


def build_router(require_user) -> APIRouter:
    r = APIRouter()

    @r.get("/kit", response_model=Kit, operation_id="get_kit")
    def get_kit(email: str = Depends(require_user)):
        return load(email)

    @r.put("/kit", response_model=Kit, operation_id="put_kit")
    def put_kit(body: Kit, email: str = Depends(require_user)):
        _check(body.slots, 1, "Kit")
        # Saved even when every slot is empty, so the user is not handed the
        # default again after clearing their Kit.
        user_settings.put(PATHS.root, email, {SETTING_ID: body.model_dump(exclude_none=True)})
        return load(email)

    return r
