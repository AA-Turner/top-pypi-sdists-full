"""News watcher API — configure and tick per-KB news watchers.

Routes:
  GET    /api/kb/{slug}/news-watch          — current config (raw + effective)
  PUT    /api/kb/{slug}/news-watch          — overwrite config; re-registers cron
  POST   /api/kb/{slug}/news-watch/tick     — fire one tick now (manual)
  GET    /api/news-watch/overview           — all configured watchers (read-only)
  PUT    /api/news-watch/global             — flip global master switch (engine on/off)

Per-KB config lives in `knowledge/{slug}/SCHEMA.md` frontmatter under
`news_watch:`. The PUT endpoint rewrites that YAML field while
preserving the body of SCHEMA.md (description, focus questions,
agent notes, etc.).

Global master switch lives in `news-watcher/config/news.yaml` at the
vault override path (created on first flip). `enabled: false` stops
cron registration AND blocks manual ticks — used to kill all news
watchers without editing per-KB SCHEMA blocks.

Contract: PUT + tick are gated by `news_watch` (default: allow).
GET + overview are read-only and bypass the contract layer.
"""
from __future__ import annotations

import asyncio
import logging
import time
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

log = logging.getLogger(__name__)

router = APIRouter(tags=["news-watch"])


# ── Schema ────────────────────────────────────────────────────────────────


class NewsTopicConfig(BaseModel):
    name: str
    enabled: bool = True
    query_variants: list[str] = []
    relevance_keywords: list[str] = []  # synonyms for the deterministic pre-filter
    cadence_cron: str = ""
    max_search_results: int = 0
    max_reviewed_per_tick: int = 0
    relevance_threshold: float | None = None
    search_time_window: str | None = None
    search_mode: str | None = None  # news | text | hybrid
    relevance_prefilter: str | None = None  # strict | lenient | off
    max_age_days: int = 0
    require_publish_date: bool | None = None


class NewsWatchConfig(BaseModel):
    enabled: bool = True
    search_time_window: str | None = None  # KB-wide default
    search_mode: str | None = None  # KB-wide default: news | text | hybrid
    relevance_prefilter: str | None = None  # KB-wide default: strict | lenient | off
    max_age_days: int = 0  # KB-wide default
    topics: list[NewsTopicConfig] = []


# ── Helpers ────────────────────────────────────────────────────────────────


def _topic_to_dict(t: NewsTopicConfig) -> dict[str, Any]:
    """Strip empty / None fields so SCHEMA.md stays clean."""
    out: dict[str, Any] = {"name": t.name, "enabled": t.enabled}
    if t.query_variants:
        out["query_variants"] = t.query_variants
    if t.relevance_keywords:
        out["relevance_keywords"] = t.relevance_keywords
    if t.cadence_cron:
        out["cadence_cron"] = t.cadence_cron
    if t.max_search_results:
        out["max_search_results"] = t.max_search_results
    if t.max_reviewed_per_tick:
        out["max_reviewed_per_tick"] = t.max_reviewed_per_tick
    if t.relevance_threshold is not None:
        out["relevance_threshold"] = t.relevance_threshold
    if t.search_time_window:
        out["search_time_window"] = t.search_time_window
    if t.search_mode:
        out["search_mode"] = t.search_mode
    if t.relevance_prefilter:
        out["relevance_prefilter"] = t.relevance_prefilter
    if t.max_age_days:
        out["max_age_days"] = t.max_age_days
    if t.require_publish_date is not None:
        out["require_publish_date"] = t.require_publish_date
    return out


# Advanced fields the current newspaper-modal UI does not yet edit. A PUT
# from that modal omits them; without carry-forward the full-replace write
# would silently strip hand-authored / API-set values (query_variants,
# synonyms, per-topic backend + prefilter posture). Preserve the on-disk
# value whenever the incoming payload leaves the field empty. A future UI
# that DOES edit a field sends a non-empty value, which wins.
_ADVANCED_TOPIC_FIELDS = (  # arch:deterministic — news_watch frontmatter field names, not strategy; strategy lives in news.yaml + the SCHEMA block
    "query_variants", "relevance_keywords", "search_mode", "relevance_prefilter",
)
_ADVANCED_KB_FIELDS = (  # arch:deterministic — news_watch frontmatter field names, not strategy
    "search_time_window", "search_mode", "relevance_prefilter", "max_age_days",
)


def _carry_forward_advanced(existing: dict[str, Any], cfg: dict[str, Any]) -> None:
    """Fill advanced fields left empty by the incoming cfg from the existing
    on-disk block. Mutates ``cfg`` in place. Topics match by name."""
    if not isinstance(existing, dict):
        return
    # KB-level
    for key in _ADVANCED_KB_FIELDS:
        if not cfg.get(key) and existing.get(key):
            cfg[key] = existing[key]
    # Per-topic (match by name)
    old_by_name = {
        str(t.get("name")): t
        for t in (existing.get("topics") or [])
        if isinstance(t, dict) and t.get("name")
    }
    for topic in cfg.get("topics") or []:
        old = old_by_name.get(str(topic.get("name")))
        if not isinstance(old, dict):
            continue
        for key in _ADVANCED_TOPIC_FIELDS:
            if not topic.get(key) and old.get(key):
                topic[key] = old[key]


def _write_news_watch_to_schema(
    vault_writer: Any,
    vault_reader: Any,
    slug: str,
    config: dict[str, Any],
) -> None:
    """Write `news_watch:` into SCHEMA.md frontmatter.

    Reads the existing SCHEMA, replaces or inserts the news_watch field
    in the YAML frontmatter, preserves the body. If SCHEMA.md doesn't
    exist, creates a minimal one.
    """
    rel_path = f"knowledge/{slug}/SCHEMA.md"
    body = ""
    metadata: dict[str, Any] = {}
    if vault_reader.exists(rel_path):
        try:
            doc = vault_reader.read(rel_path)
            metadata = dict(getattr(doc, "metadata", None) or {})
            body = getattr(doc, "content", "") or ""
        except Exception:
            log.debug("news-watch: SCHEMA read failed for %s", slug, exc_info=True)
            body = ""
            metadata = {}
    if config:
        metadata["news_watch"] = config
    else:
        metadata.pop("news_watch", None)
    # Write through the vault writer with a trust_reason so the runtime
    # guard accepts the write. This is contract-authorized at the route
    # entry by `news_watch` (the activity middleware records the action).
    vault_writer.write(
        rel_path,
        body,
        metadata=metadata,
        trust_reason="news_watch_config",
    )


# ── Routes ─────────────────────────────────────────────────────────────────


@router.get("/kb/{slug}/news-watch")
async def get_news_watch(request: Request, slug: str) -> dict[str, Any]:
    """Read the current news_watch config for a KB."""
    vault = request.app.state.vault
    rel_path = f"knowledge/{slug}/SCHEMA.md"
    if not vault.exists(rel_path):
        # KB exists but no SCHEMA.md yet — return empty config.
        return {"slug": slug, "config": {"enabled": False, "topics": []}, "exists": False}
    try:
        doc = vault.read(rel_path)
        meta = dict(getattr(doc, "metadata", None) or {})
    except Exception:
        log.debug("news-watch GET: SCHEMA read failed for %s", slug, exc_info=True)
        meta = {}
    raw = meta.get("news_watch") or {}
    if not isinstance(raw, dict):
        raw = {}
    return {"slug": slug, "config": raw, "exists": True}


# workflow:trivial — SCHEMA.md config write + cron re-registration. The user-facing news-watch workflow chain (config → cron tick → article ingest → wiki) is exercised by the news_watcher engine tests in tests/unit/automation/test_news_watcher.py.
@router.put("/kb/{slug}/news-watch")
async def put_news_watch(
    request: Request,
    slug: str,
    body: NewsWatchConfig,
) -> dict[str, Any]:
    """Overwrite the news_watch config; re-register cron jobs.

    Validates the structure, writes to SCHEMA.md, then asks the engine
    to rescan + re-register so the new topics take effect immediately
    (without a server restart). Idempotent on repeated calls.
    """
    vault = request.app.state.vault
    writer = request.app.state.vault_writer

    # Verify KB exists
    kb_root = f"knowledge/{slug}"
    if not (vault.paths.resolve(kb_root)).is_dir():
        raise HTTPException(status_code=404, detail=f"KB '{slug}' not found")

    # Build the YAML-shaped dict (strip empties).
    cfg: dict[str, Any] = {"enabled": body.enabled}
    if body.search_time_window:
        cfg["search_time_window"] = body.search_time_window
    if body.search_mode:
        cfg["search_mode"] = body.search_mode
    if body.relevance_prefilter:
        cfg["relevance_prefilter"] = body.relevance_prefilter
    if body.max_age_days:
        cfg["max_age_days"] = body.max_age_days
    cfg["topics"] = [_topic_to_dict(t) for t in body.topics]

    # Preserve advanced fields the current UI doesn't edit, so a topic save
    # from the newspaper modal can't silently strip query_variants /
    # synonyms / backend + prefilter posture the user (or API) set.
    rel_path = f"knowledge/{slug}/SCHEMA.md"
    existing_block: dict[str, Any] = {}
    if vault.exists(rel_path):
        try:
            existing_block = dict(getattr(vault.read(rel_path), "metadata", None) or {}).get(
                "news_watch"
            ) or {}
        except Exception:
            existing_block = {}
    _carry_forward_advanced(existing_block, cfg)

    try:
        _write_news_watch_to_schema(writer, vault, slug, cfg)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to write SCHEMA: {e}") from e

    # Re-discover topics across all KBs so cron lines up with new config.
    summary: dict[str, Any] = {"reregistered": False}
    engine = getattr(request.app.state, "news_watcher", None)
    if engine is not None:
        try:
            summary = await engine.discover_and_register()
            summary["reregistered"] = True
        except Exception:
            log.exception("news-watch: rediscover failed after PUT %s", slug)

    return {"slug": slug, "config": cfg, "summary": summary}


# workflow:trivial — manual trigger for the same tick path the cron uses. The full chain (tick → news_watcher engine → ingest → wiki) is locked by the engine unit tests in tests/unit/automation/test_news_watcher.py.
@router.post("/kb/{slug}/news-watch/tick")
async def tick_news_watch(
    request: Request,
    slug: str,
    body: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Manually fire one news watch tick for a (KB, topic) pair.

    Body: ``{"topic": "<topic name>"}`` — required. The topic must
    already exist + be enabled in the KB's SCHEMA news_watch block.
    """
    engine = getattr(request.app.state, "news_watcher", None)
    if engine is None:
        raise HTTPException(status_code=503, detail="news watcher engine not wired")
    body = body or {}
    topic = (body.get("topic") or "").strip()
    if not topic:
        raise HTTPException(status_code=400, detail="missing 'topic' in request body")
    result = await engine.tick(slug, topic)
    # A tick may have saved new keepers to the KB inbox — drop the feed cache
    # so the Latest News feed reflects them on the next open.
    if result.kept:
        _invalidate_captured_cache()
    return {
        "slug": slug,
        "topic": topic,
        "started_at": result.started_at,
        "finished_at": result.finished_at,
        "success": result.success,
        "error": result.error,
        "skipped_reason": result.skipped_reason,
        "query_used": result.query_used,
        "searched": result.searched,
        "filtered_in": result.filtered_in,
        "cooldown_hits": result.cooldown_hits,
        "already_in_kb": result.already_in_kb,
        "scraped": result.scraped,
        "skipped_quality": result.skipped_quality,
        "skipped_relevance": result.skipped_relevance,
        "skipped_age": result.skipped_age,
        "reviewed": result.reviewed,
        "kept": result.kept,
        "rejected": result.rejected,
        "review_errors": result.review_errors,
        "keepers": result.keepers,
    }


class GlobalSwitchBody(BaseModel):
    enabled: bool
    note: str = ""


@router.put("/news-watch/global")
async def set_news_watch_global(request: Request, body: GlobalSwitchBody) -> dict[str, Any]:
    """Flip the news-watcher global master switch (engine on/off).

    Writes ``enabled: <bool>`` into the vault override at
    ``<vault>/agntspace/system/skills/core/news-watcher/config/news.yaml``.
    Creates the file if missing. Stamps a same-line comment with the
    timestamp + optional ``note`` so the audit trail survives in plain
    sight (mirrors the manual-edit convention — see the 2026-05-12
    pause comment in the existing file).

    Re-runs the engine's discover_and_register pass on success so cron
    state matches the new master switch without a server restart.
    """
    from datetime import UTC, datetime
    from pathlib import Path

    vault = getattr(request.app.state, "vault", None)
    if vault is None:
        raise HTTPException(status_code=503, detail="vault not wired")

    # Resolve the canonical vault skill-override path. The skills dir
    # is the runtime source of truth (vault override layered over
    # bundled defaults); SkillLoader points there.
    skill_loader = getattr(request.app.state, "skills", None)
    if skill_loader is None or not hasattr(skill_loader, "_skills_dir"):
        raise HTTPException(status_code=503, detail="skill loader not wired")
    skills_dir = Path(skill_loader._skills_dir)
    cfg_path = skills_dir / "core" / "news-watcher" / "config" / "news.yaml"

    # Ensure parent dir exists (fresh vaults may not have the override tree).
    try:
        cfg_path.parent.mkdir(parents=True, exist_ok=True)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"cannot create override dir: {e}") from e

    # Read existing content if present so we preserve every other knob.
    existing = ""
    if cfg_path.is_file():
        try:
            existing = cfg_path.read_text(encoding="utf-8")
        except Exception:
            existing = ""

    ts = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    note_part = f" — {body.note.strip()}" if body.note and body.note.strip() else ""
    new_line = f"enabled: {'true' if body.enabled else 'false'}  # {ts} via UI{note_part}"

    if existing:
        # Surgical line rewrite: find any uncommented `enabled:` line and
        # replace it. If none found, prepend a minimal block.
        import re
        pattern = re.compile(r"^enabled:\s*.*$", flags=re.MULTILINE)
        if pattern.search(existing):
            new_content = pattern.sub(new_line, existing, count=1)
        else:
            new_content = new_line + "\n\n" + existing
    else:
        # Fresh override file — write minimal valid YAML.
        new_content = (
            "# news-watcher / news.yaml — vault override\n"
            "# Engine reads this layered over the shipped defaults.\n"
            "\n"
            + new_line
            + "\n"
        )

    try:
        # Atomic write via .tmp + replace so a crash mid-write can't
        # corrupt the override file.
        tmp_path = cfg_path.with_suffix(cfg_path.suffix + ".tmp")
        tmp_path.write_text(new_content, encoding="utf-8")
        tmp_path.replace(cfg_path)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"write failed: {e}") from e

    # Re-run discover_and_register so cron state matches the new switch.
    # Fail-soft: write succeeded; engine refresh is best-effort.
    rediscover_status: str = "skipped"
    # main.py assigns `news_watcher`; reading `news_watch_engine` meant this
    # re-discovery was silently skipped after every global toggle.
    engine = getattr(request.app.state, "news_watcher", None)
    if engine is not None:
        try:
            await engine.discover_and_register()
            rediscover_status = "ok"
        except Exception:
            log.exception("news-watch: discover_and_register failed after global toggle")
            rediscover_status = "failed"

    return {
        "ok": True,
        "enabled": body.enabled,
        "path": str(cfg_path),
        "rediscover": rediscover_status,
    }


@router.get("/news-watch/overview")
async def news_watch_overview(request: Request) -> dict[str, Any]:
    """List every configured news watcher across all KBs.

    Read-only. Used by the Settings → News Watcher overview page so
    the user can see all watchers in one place without browsing each
    KB's SCHEMA.
    """
    from agntspace.automation.news_watcher import (
        load_global_config,
        load_kb_news_block,
        resolve_topics,
    )

    skill_loader = getattr(request.app.state, "skills", None)
    vault = getattr(request.app.state, "vault", None)
    if vault is None:
        raise HTTPException(status_code=503, detail="vault not wired")

    global_cfg = load_global_config(skill_loader)
    items: list[dict[str, Any]] = []

    try:
        knowledge_dir = vault.paths.resolve("knowledge")
    except Exception:
        knowledge_dir = None
    if knowledge_dir and knowledge_dir.is_dir():
        for child in sorted(knowledge_dir.iterdir()):
            if not child.is_dir() or child.name.startswith(".") or child.name.startswith("_"):
                continue
            kb_slug = child.name
            block = load_kb_news_block(vault, kb_slug)
            if not block:
                continue
            topics = resolve_topics(kb_slug, block, global_cfg)
            for t in topics:
                items.append({
                    "kb_slug": t.kb_slug,
                    "name": t.name,
                    "enabled": t.enabled,
                    "cadence_cron": t.cadence_cron,
                    "query_variants": t.query_variants,
                    "max_search_results": t.max_search_results,
                    "max_reviewed_per_tick": t.max_reviewed_per_tick,
                    "relevance_threshold": t.relevance_threshold,
                    "search_time_window": t.search_time_window,
                    "max_age_days": t.max_age_days,
                    "require_publish_date": t.require_publish_date,
                    "cron_job_name": t.cron_job_name,
                })

    return {
        "items": items,
        "total": len(items),
        "has_more": False,
        "global_enabled": bool(global_cfg.get("enabled", True)),
        # Full default surface so the UI can render "Default: X" hints next
        # to every override field. Single source of truth — UI does NOT
        # mirror these constants.
        "defaults": {
            "cadence_cron": global_cfg.get("default_cadence_cron"),
            "max_search_results": global_cfg.get("default_max_search_results"),
            "max_reviewed_per_tick": global_cfg.get("default_max_reviewed_per_tick"),
            "search_time_window": global_cfg.get("default_search_time_window"),
            "max_age_days": global_cfg.get("default_max_age_days"),
            "relevance_threshold": global_cfg.get("relevance_threshold"),
            "require_publish_date": global_cfg.get("require_publish_date"),
            "llm_tier": global_cfg.get("llm_tier"),
            "reviewer_agent": global_cfg.get("reviewer_agent"),
        },
        # Backward-compatible duplicates of the two old top-level keys.
        "default_cadence_cron": global_cfg.get("default_cadence_cron"),
        "default_relevance_threshold": global_cfg.get("relevance_threshold"),
    }


# ── Captured-news feed ──────────────────────────────────────────────────────
#
# The wiki digest pages are NOT a usable news feed: ingest renames the title
# to "Digest: <filename>", re-stamps agent=librarian, and strips news_topic /
# published_at / review_score. The news-watcher's own library/inbox records
# ARE the authoritative source — real headline + topic + publish date + score.
# This feed reads those, so the user can browse captured news chronologically,
# filtered by topic, instead of hunting through the mixed knowledge wiki.

_CAPTURED_CACHE: dict[str, Any] = {"value": None, "built_at": 0.0, "ttl": 20.0, "key": None}  # arch:deterministic — cache-control state (value/built_at/ttl/key), not strategy


def _invalidate_captured_cache() -> None:
    """Clear the captured-news feed cache so a just-run tick's keepers appear
    immediately (called by the tick handler)."""
    _CAPTURED_CACHE.clear()


def _read_news_frontmatter(path: Any) -> dict[str, Any]:
    """Parse YAML frontmatter from a markdown file. Returns {} on any error."""
    try:
        import yaml  # noqa: PLC0415

        text = path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {}
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end < 0:
        return {}
    try:
        data = yaml.safe_load(text[3:end]) or {}
    except Exception:
        return {}
    return data if isinstance(data, dict) else {}


def _scan_captured_news_sync(vault: Any, kb_filter: str) -> list[dict[str, Any]]:
    """Scan KB library + inbox for news-watcher captures (news_topic set).

    Deduplicates by ``source_url`` (a keeper can briefly live in both inbox
    and library) keeping the newest copy. Skips hidden dirs (.quarantine /
    .history / .archives). Never raises — a bad file is skipped.
    """
    try:
        knowledge_dir = vault.paths.resolve("knowledge")
    except Exception:
        return []
    if not knowledge_dir.is_dir():
        return []
    by_key: dict[str, dict[str, Any]] = {}
    for kb_dir in sorted(knowledge_dir.iterdir()):
        if not kb_dir.is_dir() or kb_dir.name.startswith((".", "_")):
            continue
        if kb_filter and kb_dir.name != kb_filter:
            continue
        for sub in ("library", "inbox"):
            base = kb_dir / sub
            if not base.is_dir():
                continue
            for f in base.rglob("*.md"):
                if any(p.startswith(".") for p in f.relative_to(base).parts):
                    continue
                meta = _read_news_frontmatter(f)
                topic = str(meta.get("news_topic") or "").strip()
                if not topic:
                    continue
                url = str(meta.get("source_url") or "").strip()
                try:
                    mtime = f.stat().st_mtime
                except OSError:
                    mtime = 0.0
                raw_score = meta.get("review_score")
                try:
                    score = float(raw_score) if raw_score is not None else None
                except (TypeError, ValueError):
                    score = None
                rec = {
                    "title": str(meta.get("title") or f.stem),
                    "kb": kb_dir.name,
                    "news_topic": topic,
                    "news_query": str(meta.get("news_query") or ""),
                    "published_at": str(meta.get("published_at") or ""),
                    "review_score": score,
                    "source_url": url,
                    "source_domain": urlparse(url).netloc.replace("www.", "") if url else "",
                    "captured_at": datetime.fromtimestamp(mtime, tz=UTC).isoformat() if mtime else "",
                    "_mtime": mtime,
                }
                key = url or f"{kb_dir.name}::{f.stem}"
                prev = by_key.get(key)
                if prev is None or mtime > prev["_mtime"]:
                    by_key[key] = rec
    return list(by_key.values())


@router.get("/news-watch/captured")
async def captured_news(
    request: Request, kb: str = "", topic: str = "", limit: int = 40, offset: int = 0
) -> dict[str, Any]:
    """Browse captured news — the news-watcher's keepers, newest first.

    Reads the KB library/inbox records (real headline + topic + score +
    publish date), NOT the stripped wiki digest pages. Optional filters:
    ``kb`` slug, ``topic`` name. Sorted by ``published_at`` (fallback file
    mtime) descending. Returns ``{items, total, has_more, topics, kbs}``
    (Rule 20). ``topics``/``kbs`` are the distinct values across ALL captures
    (pre-topic-filter) so the UI can render filter chips.
    """
    vault = getattr(request.app.state, "vault", None)
    if vault is None:
        raise HTTPException(status_code=503, detail="vault not wired")

    cache_key = kb or "*"
    now = time.time()
    ttl = _CAPTURED_CACHE.get("ttl", 20.0)
    if (
        _CAPTURED_CACHE.get("key") == cache_key
        and _CAPTURED_CACHE.get("value") is not None
        and (now - _CAPTURED_CACHE.get("built_at", 0.0)) < ttl
    ):
        all_news = _CAPTURED_CACHE["value"]
    else:
        all_news = await asyncio.to_thread(_scan_captured_news_sync, vault, kb)
        # ``.clear()`` (the invalidation site) may have emptied the dict, so
        # restore ttl alongside the fresh value.
        _CAPTURED_CACHE.update({"value": all_news, "built_at": now, "key": cache_key, "ttl": ttl})

    topics = sorted({a["news_topic"] for a in all_news if a.get("news_topic")})
    kbs = sorted({a["kb"] for a in all_news if a.get("kb")})

    filtered = [a for a in all_news if not topic or a.get("news_topic") == topic]

    def _pub_key(a: dict[str, Any]) -> float:
        pa = a.get("published_at") or ""
        try:
            return datetime.fromisoformat(pa.replace("Z", "+00:00")).timestamp()
        except (ValueError, TypeError):
            return float(a.get("_mtime", 0.0))

    filtered.sort(key=_pub_key, reverse=True)

    total = len(filtered)
    safe_offset = max(0, offset)
    safe_limit = max(1, min(200, limit))
    sliced = filtered[safe_offset : safe_offset + safe_limit]
    items = [{k: v for k, v in a.items() if not k.startswith("_")} for a in sliced]
    return {
        "items": items,
        "total": total,
        "has_more": safe_offset + len(sliced) < total,
        "topics": topics,
        "kbs": kbs,
    }
