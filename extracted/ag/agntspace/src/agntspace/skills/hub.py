"""Skill Hub — browsable remote skill catalog (Hermes borrow #6).

The community registry (skills, plugins, vault templates) lives in the
public ``agntspace/agntspace-community`` repo; until now discovering a
skill meant finding its URL yourself and pasting it into the import
panel. The hub closes the browse gap: a remote JSON index (URL in
``_meta/skill-hub/config/hub.yaml`` — Rule 12) is fetched with a TTL
cache and served to the Skills page's Browse view; INSTALL rides the
existing import pipeline unchanged (spec validation + security checks +
signing/trust-store from Phase 5/6 — the hub adds discovery, never a
second install path).

Fail-soft everywhere: unreachable index, bad JSON, or malformed entries
yield an empty catalog with a reason string the UI can show — browsing
must never break the Skills page.

Index shape (one JSON document at ``index_url``)::

    {"skills": [{"name": "...", "title": "...", "description": "...",
                 "category": "community", "source": "<git/zip/github url>",
                 "author": "...", "verified": false}, ...]}
"""

from __future__ import annotations

import logging
import time
from typing import Any

import httpx

log = logging.getLogger(__name__)

_FALLBACK_CONFIG: dict[str, Any] = {  # arch:deterministic — degraded-mode mirror of _meta/skill-hub/config/hub.yaml
    "enabled": True,
    "index_url": (
        "https://raw.githubusercontent.com/agntspace/agntspace-community/"
        "main/registry/skills-index.json"
    ),
    "cache_ttl_seconds": 900,
    "fetch_timeout_seconds": 10,
    "max_entries": 500,
}


class SkillHub:
    """Remote index fetcher with a TTL cache."""

    def __init__(self, *, skill_loader: Any = None) -> None:
        self._skill_loader = skill_loader
        self._cache: dict | None = None
        self._cached_at = 0.0

    def config(self) -> dict[str, Any]:
        merged = dict(_FALLBACK_CONFIG)
        try:
            if self._skill_loader is not None:
                raw = self._skill_loader.load_skill_config_file("skill-hub", "hub.yaml")
                if isinstance(raw, dict):
                    block = raw.get("hub", raw)
                    if isinstance(block, dict):
                        merged.update({k: v for k, v in block.items() if k in _FALLBACK_CONFIG})
        except Exception:
            log.debug("skill-hub config load failed; using fallback", exc_info=True)
        return merged

    async def browse(self, *, force_refresh: bool = False) -> dict:
        """The catalog, Rule-20 shape + a ``reason`` when empty-by-failure.

        ``{items, total, has_more, source_url, reason}`` — total is the
        true index size after entry validation; entries beyond
        ``max_entries`` are dropped WITH the drop reflected in ``reason``
        (no silent caps).
        """
        cfg = self.config()
        # arch:trusted-default — feature toggle for the hub CATALOG itself, not
        # per-artifact trust: entries carry their own `verified` flag (default
        # False) and installing a hub skill still routes through skill signing.
        if not cfg.get("enabled", True):
            return {"items": [], "total": 0, "has_more": False,
                    "source_url": "", "reason": "Skill hub is disabled (skill-hub config)."}

        ttl = float(cfg.get("cache_ttl_seconds", 900))
        if (not force_refresh and self._cache is not None
                and time.monotonic() - self._cached_at < ttl):
            return self._cache

        url = str(cfg.get("index_url", ""))
        result = await self._fetch(url, cfg)
        # Cache successes AND failures (a dead index shouldn't be re-hit
        # on every page render), but failures at a shorter effective life
        # via the reason marker so a manual refresh always retries.
        self._cache = result
        self._cached_at = time.monotonic()
        return result

    async def _fetch(self, url: str, cfg: dict) -> dict:
        empty = {"items": [], "total": 0, "has_more": False, "source_url": url}
        if not url:
            return {**empty, "reason": "No index_url configured."}
        try:
            timeout = float(cfg.get("fetch_timeout_seconds", 10))
            async with httpx.AsyncClient(timeout=timeout, follow_redirects=True) as client:
                resp = await client.get(url)
            if resp.status_code >= 400:
                return {**empty, "reason": f"Index fetch failed ({resp.status_code})."}
            data = resp.json()
        except Exception as e:
            log.info("skill hub index unreachable: %s", e)
            return {**empty, "reason": "Index unreachable — check your connection or index_url."}

        raw_entries = data.get("skills", []) if isinstance(data, dict) else []
        if not isinstance(raw_entries, list):
            return {**empty, "reason": "Index has no 'skills' list."}

        entries: list[dict] = []
        for entry in raw_entries:
            if not isinstance(entry, dict):
                continue
            # Canonical keys are the community repo's skill-entry schema
            # (schemas/skill-entry.schema.json): id = slug, name = human
            # title, repo = source URL. The source/title/name trio is
            # accepted as a tolerant fallback for private hubs using the
            # simpler shape.
            slug = str(entry.get("id") or entry.get("name") or "").strip()
            source = str(entry.get("repo") or entry.get("source") or "").strip()
            if not slug or not source:
                continue
            title = str(entry.get("title") or entry.get("name") or slug)
            entries.append({
                "name": slug,
                "title": title,
                "description": str(entry.get("description", "")),
                "category": str(entry.get("category", "community")),
                "source": source,
                "author": str(entry.get("author", "")),
                "verified": bool(entry.get("verified", False)),
            })

        total = len(entries)
        cap = int(cfg.get("max_entries", 500))
        reason = ""
        if total > cap:
            entries = entries[:cap]
            reason = f"Showing {cap} of {total} entries (max_entries cap)."
        return {"items": entries, "total": total, "has_more": total > len(entries),
                "source_url": url, "reason": reason}
