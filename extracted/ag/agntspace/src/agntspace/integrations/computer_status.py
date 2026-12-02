"""ONE aggregation of "what is the agent's computer doing" — the route, the
``computer_status`` tool and ``agntspace computer status`` all read this
(bots B2, 2026-09-03; Rule 25's shared-path corollary: the number the agent
quotes and the number the UI shows come from the same function, so they
cannot disagree).

Answers the questions a user actually asks: is the browser runtime usable
here (and if not, why and what to do), which process owns it, which
screens are open and for whom, which sites are signed in and which agents
may use them, is a sign-in window open right now.
"""

from __future__ import annotations

from typing import Any

from agntspace.automation.remediation import annotate_remediation
from agntspace.integrations.browser_profile import SITE_POLICIES
from agntspace.integrations.browser_screens import chromium_status
from agntspace.integrations.browser_vision import VISION_POLICIES

__all__ = ["build_computer_status", "build_ffmpeg_status"]


def build_ffmpeg_status(app_state: Any, *, fresh: bool = False) -> dict[str, Any]:
    """The FFmpeg resolver's status, annotated with the catalog's cause and
    remedies when it is not ok (Rule 26 — one explanation everywhere).
    Never raises."""
    from agntspace.infra.ffmpeg import resolve

    status = resolve(fresh=fresh)
    if not status.get("ok"):
        annotate_remediation([status], getattr(app_state, "remediation_catalog", None),
                             signal_keys=("reason",), error_keys=("detail",))
    return status


def build_computer_status(app_state: Any) -> dict[str, Any]:
    """Never raises; every field is measured from the live objects."""
    pool = getattr(app_state, "browser", None)
    profile = getattr(app_state, "browser_profile", None)
    installer = getattr(app_state, "browser_installer", None)
    owner = getattr(app_state, "browser_runtime_owner", None)
    mode = getattr(app_state, "process_mode", None)
    mode_name = getattr(mode, "value", None) or (str(mode) if mode else "")

    chromium = chromium_status()
    if not chromium.get("ok"):
        # The cause + remedies come from the failure-remediation catalog (Rule 26 —
        # ONE explanation everywhere; the Settings card renders `remedies` and
        # its `install_browser` auto action), never from prose typed here.
        annotate_remediation([chromium], getattr(app_state, "remediation_catalog", None),
                             signal_keys=("reason",), error_keys=("detail",))

    screens = []
    running = False
    if pool is not None:
        try:
            screens = pool.list_screens()
            running = bool(getattr(pool, "running", False))
        except Exception:  # noqa: BLE001
            screens = []

    sites: list[dict[str, Any]] = []
    sign_ins: list[dict[str, Any]] = []
    vault_id = ""
    if profile is not None:
        try:
            sites = profile.sites()
            sign_ins = [s for s in profile.sign_ins() if s.get("status") in ("opening", "open")]
            vault_id = getattr(profile, "vault_id", "") or ""
        except Exception:  # noqa: BLE001
            sites, sign_ins = [], []

    install = {"state": "idle", "detail": ""}
    if installer is not None:
        try:
            install = installer.status()
        except Exception:  # noqa: BLE001
            install = {"state": "unknown", "detail": ""}

    keep_awake = getattr(app_state, "keep_awake", None)
    keep_awake_status: dict[str, Any] = {"enabled": False, "backend": "none", "backend_reason": "not initialised", "active": False, "since": None, "sources": {}}
    if keep_awake is not None:
        try:
            keep_awake_status = keep_awake.status()
        except Exception:  # noqa: BLE001
            pass

    # VID1-01: FFmpeg beside Chromium — the same status the Settings row,
    # GET /api/video/ffmpeg and `agntspace ffmpeg status` read.
    ffmpeg = build_ffmpeg_status(app_state)

    return {
        "owner": bool(owner) if owner is not None else pool is not None,
        "process_mode": mode_name,
        "runtime_running": running,
        "chromium": chromium,
        "ffmpeg": ffmpeg,
        "install": install,
        # B6: the keep-awake hold (enabled, backend, holding now, what for)
        "keep_awake": keep_awake_status,
        "screens": screens,
        "screens_total": len(screens),
        "max_screens": getattr(pool, "max_screens", None),
        "sites": sites,
        "sites_total": len(sites),
        "sign_ins": sign_ins,
        "vault_id": vault_id,
        # The sign-in catalog's keys — so the agent can offer "sign in to X" by
        # the same names the page shows (the full list is GET /api/browser/site-catalog).
        "catalog_keys": [s.key for s in getattr(getattr(app_state, "browser_site_catalog", None), "sites", [])],
        "policies": {
            "site_policies": list(SITE_POLICIES),
            "vision_policies": list(VISION_POLICIES),
        },
    }
