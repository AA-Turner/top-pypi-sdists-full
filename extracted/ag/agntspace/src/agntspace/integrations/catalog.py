"""The integration catalog: every app the agent can be connected to, in one list.

The Plugins page, the ``integrations_status`` agent tool and
``agntspace integrations`` all read :func:`build_integration_catalog`, so the
three can never disagree about what is connected (Rule 25).

Which integrations exist, their category, where each is set up and how it is
disconnected live in ``_meta/integration-catalog/config/catalog.yaml``
(Rule 12). This module only reads state: each probe asks the service that
owns the integration. A probe that cannot read its service reports
``unknown`` with a reason, never ``not_connected`` — an unreadable state is
not an absent connection (Rule 16).
"""

from __future__ import annotations

import asyncio
import logging
import sys
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

log = logging.getLogger(__name__)

SKILL = "integration-catalog"
CONFIG_FILE = "catalog.yaml"

CONNECTED = "connected"
ATTENTION = "attention"
NOT_CONNECTED = "not_connected"
UNAVAILABLE = "unavailable"
UNKNOWN = "unknown"
STATES = (CONNECTED, ATTENTION, NOT_CONNECTED, UNAVAILABLE, UNKNOWN)


@dataclass
class ProbeResult:
    """What one probe read. ``reason`` is a machine code the UI translates."""

    state: str
    reason: str = ""
    accounts: list[dict[str, Any]] = field(default_factory=list)


Probe = Callable[[Any, str], Awaitable[ProbeResult]]


# ── probes ──────────────────────────────────────────────────────────────────


async def _probe_email_accounts(state: Any, _arg: str) -> ProbeResult:
    reg = getattr(state, "email_registry", None)
    if reg is None:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    # Graph mailboxes are listed under Microsoft 365; this entry is the
    # IMAP/SMTP accounts the email form connects.
    rows = [r for r in reg.list_accounts() if str(r.get("kind") or "imap") != "m365"]
    accounts = [
        {"id": r["id"], "label": r.get("email") or r["id"], "connected": bool(r.get("connected"))}
        for r in rows
    ]
    return _from_accounts(accounts)


async def _probe_m365(state: Any, _arg: str) -> ProbeResult:
    oauth = getattr(state, "m365_calendar_oauth", None)
    if oauth is None:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    accounts = [
        {"id": a["slug"], "label": a.get("label") or a["slug"], "connected": bool(a.get("connected"))}
        for a in oauth.list_accounts()
    ]
    return _from_accounts(accounts)


async def _probe_google(state: Any, _arg: str) -> ProbeResult:
    oauth = getattr(state, "google_oauth", None)
    if oauth is None:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    if oauth.is_connected():
        return ProbeResult(CONNECTED)
    return ProbeResult(NOT_CONNECTED, "" if oauth.is_client_configured() else "client_not_configured")


def outlook_calendar_status(oauth: Any) -> dict[str, Any]:
    """Outlook calendar state: the connection AND the calendar permission.

    Shared by ``GET /api/calendar/outlook/status`` and the catalog. The two are
    reported apart because an account connected before ``Calendars.Read`` was
    requested refreshes fine and is denied on every calendar call; one
    "connected" boolean turns that into a mystery empty calendar.
    """
    if oauth is None:
        return {"available": False, "connected": False, "accounts": []}
    from agntspace.integrations.m365_graph_oauth import CALENDAR_SCOPE

    try:
        slugs = list(oauth.connected_account_slugs())
    except Exception:  # noqa: BLE001 — a store read failure reads as "no accounts"
        slugs = []
    if not slugs:
        try:
            if oauth.is_connected():
                slugs = [""]
        except Exception:  # noqa: BLE001
            pass
    accounts = [
        {"slug": slug or "default", "calendar_access": bool(oauth.has_scope(CALENDAR_SCOPE, slug or None))}
        for slug in slugs
    ]
    return {
        "available": True,
        "connected": bool(accounts),
        "accounts": accounts,
        "total": len(accounts),
        "needs_reconnect": [a["slug"] for a in accounts if not a["calendar_access"]],
    }


async def _probe_outlook_calendar(state: Any, _arg: str) -> ProbeResult:
    status = outlook_calendar_status(getattr(state, "m365_calendar_oauth", None))
    if not status["available"]:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    accounts = [
        {"id": a["slug"], "label": a["slug"], "connected": a["calendar_access"]}
        for a in status["accounts"]
    ]
    if not accounts:
        return ProbeResult(NOT_CONNECTED, "needs_microsoft_365")
    if status["needs_reconnect"]:
        return ProbeResult(ATTENTION, "calendar_permission_missing", accounts)
    return ProbeResult(CONNECTED, "", accounts)


async def _probe_calendar_feeds(state: Any, _arg: str) -> ProbeResult:
    svc = getattr(state, "calendar_feed_service", None)
    if svc is None:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    result = await svc.list_feeds()
    feeds = result.get("items") if isinstance(result, dict) else None
    if not isinstance(feeds, list):
        return ProbeResult(UNKNOWN, "unreadable_status")
    accounts = []
    failing = False
    for f in feeds:
        if not isinstance(f, dict):
            continue
        healthy = not f.get("last_error") and f.get("last_status") in ("", "ok", None)
        failing = failing or not healthy
        accounts.append({
            "id": str(f.get("id") or f.get("url") or ""),
            "label": str(f.get("name") or f.get("url") or ""),
            "connected": healthy,
        })
    if not accounts:
        return ProbeResult(NOT_CONNECTED)
    return ProbeResult(ATTENTION if failing else CONNECTED, "feed_failing" if failing else "", accounts)


async def _probe_channel(state: Any, name: str) -> ProbeResult:
    manager = getattr(state, "channel_manager", None)
    if manager is None:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    channel = manager.get_channel(name)
    if channel is not None and channel.is_connected:
        return ProbeResult(CONNECTED)
    return ProbeResult(NOT_CONNECTED)


async def _probe_credential(state: Any, service: str) -> ProbeResult:
    store = getattr(state, "credential_store", None)
    if store is None:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    return ProbeResult(CONNECTED if service in store.list_services() else NOT_CONNECTED)


async def _probe_perplexity(state: Any, _arg: str) -> ProbeResult:
    store = getattr(state, "credential_store", None)
    if store is None:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    from agntspace.infra.credentials import load_perplexity_credentials

    creds = load_perplexity_credentials(
        credential_store=store, settings_service=getattr(state, "settings_service", None),
    )
    key = (creds.get("api_key") or "").strip() if isinstance(creds, dict) else ""
    return ProbeResult(CONNECTED if key else NOT_CONNECTED)


async def _probe_browser(state: Any, _arg: str) -> ProbeResult:
    from agntspace.integrations.browser_screens import chromium_status

    # A cold Playwright probe starts a driver. Keep the existing 20 s wait
    # bound without joining its thread on the web loop. The catalog needs
    # neither FFmpeg nor the other probes in the full computer status.
    chromium = await asyncio.wait_for(asyncio.to_thread(chromium_status), timeout=20)
    if not chromium.get("ok"):
        return ProbeResult(NOT_CONNECTED, "browser_not_installed")
    profile = getattr(state, "browser_profile", None)
    sites = await asyncio.to_thread(profile.sites) if profile is not None else []
    accounts = [
        {"id": str(s.get("host") or ""), "label": str(s.get("host") or ""), "connected": True}
        for s in sites or []
        if isinstance(s, dict) and s.get("host")
    ]
    return ProbeResult(CONNECTED, "", accounts)


async def _probe_mcp(state: Any, _arg: str) -> ProbeResult:
    client = getattr(state, "mcp_client", None)
    if client is None:
        return ProbeResult(UNAVAILABLE, "service_not_running")
    accounts = []
    failing = False
    for s in client.list_servers():
        ok = s.get("status") == "connected"
        broken = bool(s.get("last_error")) or s.get("status") in ("failed", "circuit_open")
        failing = failing or broken
        accounts.append({"id": s["name"], "label": s["name"], "connected": ok})
    if not accounts:
        return ProbeResult(NOT_CONNECTED)
    return ProbeResult(ATTENTION if failing else CONNECTED, "server_failing" if failing else "", accounts)


PROBES: dict[str, Probe] = {
    "email_accounts": _probe_email_accounts,
    "m365": _probe_m365,
    "google": _probe_google,
    "outlook_calendar": _probe_outlook_calendar,
    "calendar_feeds": _probe_calendar_feeds,
    "channel": _probe_channel,
    "credential": _probe_credential,
    "perplexity": _probe_perplexity,
    "browser": _probe_browser,
    "mcp": _probe_mcp,
}


def _from_accounts(accounts: list[dict[str, Any]]) -> ProbeResult:
    """Accounts → state: none = not connected; some down = needs attention."""
    if not accounts:
        return ProbeResult(NOT_CONNECTED)
    if all(a["connected"] for a in accounts):
        return ProbeResult(CONNECTED, "", accounts)
    if any(a["connected"] for a in accounts):
        return ProbeResult(ATTENTION, "account_disconnected", accounts)
    return ProbeResult(ATTENTION, "all_accounts_disconnected", accounts)


# ── catalog ─────────────────────────────────────────────────────────────────


def load_config(skill_loader: Any) -> dict[str, Any]:
    if skill_loader is None or not hasattr(skill_loader, "load_skill_config_file"):
        return {}
    try:
        cfg = skill_loader.load_skill_config_file(SKILL, CONFIG_FILE)
    except Exception:  # noqa: BLE001 — a missing file degrades to an empty catalog, logged below
        log.warning("integration catalog: %s could not be read", CONFIG_FILE, exc_info=True)
        return {}
    return cfg if isinstance(cfg, dict) else {}


def _tools_by_integration(registry: Any) -> dict[str, list[str]]:
    if registry is None:
        return {}
    try:
        rows = registry.list_integrations()
    except Exception:  # noqa: BLE001
        return {}
    return {str(r.get("name")): list(r.get("tools") or []) for r in rows if isinstance(r, dict)}


async def _run_probe(entry: dict[str, Any], state: Any) -> ProbeResult:
    platforms = entry.get("platforms")
    if isinstance(platforms, list) and platforms and sys.platform not in platforms:
        return ProbeResult(UNAVAILABLE, "platform")
    probe = PROBES.get(str(entry.get("probe") or ""))
    if probe is None:
        return ProbeResult(UNKNOWN, "unknown_probe")
    try:
        return await probe(state, str(entry.get("probe_arg") or ""))
    except Exception as exc:  # noqa: BLE001 — one unreadable service must not blank the page
        log.warning("integration catalog: probe %s failed: %s", entry.get("id"), exc, exc_info=True)
        return ProbeResult(UNKNOWN, "probe_failed")


def _connect_target(entry: dict[str, Any]) -> dict[str, str]:
    anchor = str(entry.get("settings_anchor") or "")
    if anchor:
        return {"href": f"/settings#{anchor}", "settings_anchor": anchor}
    return {"href": str(entry.get("href") or ""), "settings_anchor": ""}


def _disconnect(entry: dict[str, Any]) -> dict[str, Any] | None:
    spec = entry.get("disconnect")
    if not isinstance(spec, dict) or not spec.get("route"):
        return None
    return {
        "route": str(spec["route"]),
        "per_account": bool(spec.get("per_account")),
        "body_key": str(spec.get("body_key") or ""),
    }


async def build_integration_catalog(state: Any) -> dict[str, Any]:
    """Every integration with its state. ``state`` is ``app.state``."""
    cfg = load_config(getattr(state, "skills", None))
    entries = [e for e in cfg.get("integrations") or [] if isinstance(e, dict) and e.get("id")]
    categories = [str(c) for c in cfg.get("categories") or []]
    tools = _tools_by_integration(getattr(state, "registry", None))

    items: list[dict[str, Any]] = []
    for entry in entries:
        result = await _run_probe(entry, state)
        tools_integration = str(entry.get("tools_integration") or "")
        items.append({
            "id": str(entry["id"]),
            "category": str(entry.get("category") or ""),
            "state": result.state,
            "reason": result.reason,
            "accounts": result.accounts,
            "tools": tools.get(tools_integration, []) if tools_integration else [],
            "connect": _connect_target(entry),
            "disconnect": _disconnect(entry),
        })

    counts = {s: sum(1 for i in items if i["state"] == s) for s in STATES}
    # bounded by domain — one row per catalog entry; never paginated
    return {"items": items, "total": len(items), "counts": counts, "categories": categories}
