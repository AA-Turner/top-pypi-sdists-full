"""Sidebar badge counts + their per-item toggles.

One endpoint feeds every badge, replacing the five parallel fetches the
sidebar used to fire on a 30-second poll (and the eight it would have needed).
The counts themselves come from :mod:`agntspace.activity.nav_badges`, which
composes the existing authorities rather than counting anything itself.

Preferences live in ``config.toml`` under ``[ui]``:

    nav_badges = true            # master switch
    nav_badges_off = ["logs"]    # per-item opt-OUT

An opt-OUT list rather than an opt-in map is deliberate: a badge added later
is on by default with no migration, and a user who has never opened Settings
has an empty list rather than a stale map missing the new key.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.activity.nav_badges import (
    BADGE_KEYS,
    BADGE_LABELS,
    build_nav_badges,
)

log = logging.getLogger(__name__)

router = APIRouter(prefix="/nav-badges", tags=["nav-badges"])

_SECTION = "ui"
_MASTER_KEY = "nav_badges"
_OFF_KEY = "nav_badges_off"


def _prefs(request: Request) -> tuple[bool, set[str]]:
    """``(enabled, disabled_keys)``. Defaults to ON with nothing disabled."""
    svc = getattr(request.app.state, "settings_service", None)
    if svc is None:
        return (True, set())
    try:
        enabled = bool(svc.get_value(_SECTION, _MASTER_KEY, True))
        raw = svc.get_value(_SECTION, _OFF_KEY, []) or []
        off = {str(k).strip() for k in raw if str(k).strip() in BADGE_KEYS}
    except Exception:
        log.debug("nav-badges: preference read failed", exc_info=True)
        return (True, set())
    return (enabled, off)


@router.get("")
async def list_nav_badges(request: Request) -> dict:
    """Counts for every ENABLED badge.

    A disabled badge is omitted rather than zeroed: zero is a claim
    ("nothing is waiting") and the user turning a badge off has not said
    anything about the underlying queue.

    Returns ``{"enabled", "badges": {key: {count, exact}}, "disabled": [...]}``.
    """
    enabled, off = _prefs(request)
    if not enabled:
        return {"enabled": False, "badges": {}, "disabled": sorted(off)}
    try:
        result = await build_nav_badges(request.app.state)
    except Exception:
        # A badge feed must never break the shell that renders around it.
        log.exception("nav-badges: build failed")
        return {"enabled": True, "badges": {}, "disabled": sorted(off)}
    badges = {k: v for k, v in (result.get("badges") or {}).items() if k not in off}
    return {"enabled": True, "badges": badges, "disabled": sorted(off)}


@router.get("/settings")
async def get_nav_badge_settings(request: Request) -> dict:
    """The toggles, with every togglable key and its label.

    The UI renders from THIS list rather than its own copy, so a badge added
    server-side appears in Settings without a matching frontend edit.
    """
    enabled, off = _prefs(request)
    return {
        "enabled": enabled,
        "items": [
            {"key": k, "label": BADGE_LABELS.get(k, k), "enabled": k not in off}
            for k in BADGE_KEYS
        ],
    }


class NavBadgeSettings(BaseModel):
    enabled: bool | None = None
    # Per-item map of key -> enabled. Partial: only the keys present change,
    # so the UI can send one toggle without resending the whole set.
    items: dict[str, bool] | None = None


@router.put("/settings")
async def set_nav_badge_settings(request: Request, body: NavBadgeSettings) -> dict:
    """Update the master switch and/or individual badges."""
    svc = getattr(request.app.state, "settings_service", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="Settings service not wired")

    _, off = _prefs(request)
    if body.enabled is not None:
        svc.set_value(_SECTION, _MASTER_KEY, bool(body.enabled))
    if body.items:
        for key, on in body.items.items():
            if key not in BADGE_KEYS:
                # Refuse silently-wrong input rather than persisting a key
                # nothing will ever read.
                raise HTTPException(status_code=400, detail=f"Unknown badge: {key}")
            off.discard(key) if on else off.add(key)
        svc.set_value(_SECTION, _OFF_KEY, sorted(off))

    return await get_nav_badge_settings(request)
