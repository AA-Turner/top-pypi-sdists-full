"""The sign-in site catalog — the cards on Settings → Computer (2026-09-06).

Which sites get a card, their hosts, login pages and icons is strategy, so
it lives in ``_meta/browser-computer/config/site-catalog.yaml`` (Rule 12).
This module is the engine over it: load, validate, and hand ONE list to the
route, the CLI and ``computer_status`` (Rule 25 — the agent can name the
same sites the page shows).

Validation is the pool's own rule for a headed sign-in: the login page MUST
be on the entry's host (``ScreenPool.sign_in`` refuses a start page
elsewhere), so an entry that would be refused at click time is dropped at
load time with a warning — a card that cannot work is worse than no card.
"""

from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass, field
from typing import Any

from agntspace.integrations.browser_profile import host_of

log = logging.getLogger(__name__)

__all__ = ["ICON_KINDS", "CatalogSite", "load_site_catalog", "site_catalog_entry"]

SKILL_NAME = "browser-computer"
CATALOG_FILE = "site-catalog.yaml"

ICON_KINDS = ("simple", "letter")  # arch:deterministic — closed vocabulary the UI's icon map shares
_KEY_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,40}$")
_COLOR_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


@dataclass
class CatalogSite:
    key: str
    name: str
    host: str
    login_url: str
    icon_kind: str = "letter"
    icon: str = ""  # the simple-icons slug when icon_kind == "simple"
    color: str = ""
    category: str = "other"
    featured: bool = False
    note: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class SiteCatalog:
    sites: list[CatalogSite] = field(default_factory=list)
    categories: list[str] = field(default_factory=list)

    def by_key(self, key: str) -> CatalogSite | None:
        key = (key or "").strip().lower()
        return next((s for s in self.sites if s.key == key), None)

    def to_dict(self) -> dict[str, Any]:
        return {"sites": [s.to_dict() for s in self.sites], "categories": list(self.categories), "total": len(self.sites)}


def _on_host(url: str, host: str) -> bool:
    h = host_of(url)
    return bool(h) and (h == host or h.endswith("." + host))


def _parse_entry(raw: Any) -> CatalogSite | None:
    if not isinstance(raw, dict):
        return None
    key = str(raw.get("key") or "").strip().lower()
    name = str(raw.get("name") or "").strip()
    host = host_of(str(raw.get("host") or ""))
    login_url = str(raw.get("login_url") or "").strip()
    if not (_KEY_RE.match(key) and name and host and login_url):
        log.warning("site-catalog entry %r dropped: key/name/host/login_url required", key or raw)
        return None
    if "://" not in login_url:
        login_url = "https://" + login_url
    if not _on_host(login_url, host):
        log.warning("site-catalog entry %r dropped: login_url %s is not on host %s (the sign-in window would refuse it)", key, login_url, host)
        return None
    icon_spec = str(raw.get("icon") or "letter").strip().lower()
    if icon_spec.startswith("simple:") and icon_spec[len("simple:"):]:
        icon_kind, icon = "simple", icon_spec[len("simple:"):]
    else:
        icon_kind, icon = "letter", ""
    color = str(raw.get("color") or "").strip()
    if color and not _COLOR_RE.match(color):
        log.warning("site-catalog entry %r: color %r ignored (expect #RRGGBB)", key, color)
        color = ""
    return CatalogSite(
        key=key, name=name, host=host, login_url=login_url, icon_kind=icon_kind, icon=icon, color=color,
        category=str(raw.get("category") or "other").strip().lower() or "other",
        featured=bool(raw.get("featured", False)), note=str(raw.get("note") or "").strip(),
    )


def load_site_catalog(skill_loader: Any) -> SiteCatalog:
    """The shipped catalog, validated. Unreadable → empty (the page then shows
    only the "Other site…" card, never a broken grid)."""
    if skill_loader is None:
        return SiteCatalog()
    try:
        raw = skill_loader.load_skill_config_file(SKILL_NAME, CATALOG_FILE)
    except Exception:
        log.debug("site catalog unavailable", exc_info=True)
        return SiteCatalog()
    if not isinstance(raw, dict):
        return SiteCatalog()
    sites: list[CatalogSite] = []
    seen: set[str] = set()
    for entry in raw.get("sites") or []:
        site = _parse_entry(entry)
        if site is None:
            continue
        if site.key in seen:
            log.warning("site-catalog: duplicate key %r dropped", site.key)
            continue
        seen.add(site.key)
        sites.append(site)
    categories = [str(c).strip().lower() for c in (raw.get("categories") or []) if str(c).strip()]
    for s in sites:  # a category the list forgot still renders, at the end
        if s.category not in categories:
            categories.append(s.category)
    return SiteCatalog(sites=sites, categories=categories)


def site_catalog_entry(app_state: Any, key: str) -> CatalogSite | None:
    """The catalog entry behind a key, for callers that hold ``app.state``."""
    catalog = getattr(app_state, "browser_site_catalog", None)
    return catalog.by_key(key) if catalog is not None else None
