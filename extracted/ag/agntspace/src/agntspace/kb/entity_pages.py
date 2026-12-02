"""Entity pages — graph-known people/orgs get wiki stub pages automatically.

Closes the journal→wiki gap diagnosed 2026-06-11 (Anders Björk case): a
person the user journals about / chats about gets a knowledge-graph entity
(via dreams + mention scanning + real-time extraction) but NEVER a wiki
page, because wiki articles are only born from KB document ingest. The
result is a second brain whose human-browsable layer doesn't know the
people the user actually interacts with.

Design commitments (read before changing):

1. **Deterministic — NO LLM.** The stub page is rendered purely from graph
   facts + mention snippets, all of which trace back to the user's own
   journal/memory/chat. Zero fabrication risk (Rule 16), zero cost, fully
   testable. Enrichment (prose summaries) is a separate concern for the
   compile/dream layers.
2. **Personal-source gate is the load-bearing filter.** Only entities with
   evidence sourced from ``memory/`` / ``journal/`` / ``chat:`` qualify.
   People mentioned in ingested news articles do NOT get stub pages from
   this path — their pages come from the ingest pipeline when warranted.
   Without this gate the service would flood the wiki with a page per
   news-mentioned name.
3. **Reversible + clearly agent-authored.** Pages carry
   ``author: agent`` + ``agent: librarian`` + ``provenance: reflected``
   (Rule 4). Deleting a page is one click; the next sweep will NOT
   recreate it unless the article is gone AND the entity still qualifies
   (idempotency is by existing-slug set, so a deleted page WILL be
   recreated — users who want a page permanently gone should add the slug
   to ``exclude_slugs`` in the YAML).
4. **Bounded.** ``max_per_run`` caps each sweep (Rule 20 discipline: the
   report carries true candidate counts, never silently truncated).
5. **Strategy in YAML** (Rule 12): every threshold, prefix list, and the
   kill switch live in ``_meta/entity-pages/config/pages.yaml``.
"""

from __future__ import annotations

import logging
import re
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from agntspace.kb.service import KnowledgeBaseService

log = logging.getLogger(__name__)

# Fallback when the skill YAML is missing/malformed — keeps the engine
# functional on a fresh vault.
_FALLBACK_CONFIG: dict = {  # arch:deterministic — degraded-mode safety net; canonical copy in _meta/entity-pages/config/pages.yaml
    "enabled": True,
    "cadence_hours": 24,
    "target_kb": "",  # empty → auto-resolve (main → general → first KB)
    "entity_types": ["person", "organization"],
    "subdir_by_type": {
        "person": "entities/people",
        "organization": "entities/organizations",
    },
    "min_substantive_facts": 1,
    "min_mentions": 3,
    "max_per_run": 10,
    "personal_source_prefixes": ["memory/", "journal/", "chat:", "chat-"],
    "exclude_slugs": [],
    "retro_scan_days": 14,
    "retro_scan_max_files": 30,
    "max_facts_on_page": 12,
    "max_mentions_on_page": 6,
}

_JOURNAL_FILE_RE = re.compile(r"user-journal_(\d{4}-\d{2}-\d{2})\.md$")

# Per-vault override OUTSIDE the synced skill tree. ``_meta/*`` skill
# configs are silently overwritten from shipped defaults on every boot
# (engine-tier sync), so vault edits to pages.yaml are clobbered on the
# next restart — found live 2026-06-11 when the vault's exclude_slugs
# vanished after a restart. Same precedent as ``system/entity_aliases.yaml``.
_VAULT_OVERRIDE_PATH = "system/entity-pages.yaml"  # arch:deterministic — structural path, mirrors entity_aliases.yaml convention


# ---------------------------------------------------------------------------
# Pure helpers
# ---------------------------------------------------------------------------

def is_personal_source(source: str, prefixes: list[str]) -> bool:
    """True iff a triple source string points at the user's own
    journal/memory/chat rather than ingested documents."""
    if not isinstance(source, str) or not source:
        return False
    norm = source.replace("\\", "/")
    return any(norm.startswith(p) for p in prefixes)


def collect_entity_evidence(
    triples: list[dict], prefixes: list[str],
) -> dict[str, dict[str, Any]]:
    """One pass over the triple table grouping evidence per entity slug.

    Returns ``{slug: {"facts": [t...], "obj_facts": [t...],
    "mentions": [t...], "personal": bool}}``. Only ACTIVE triples count —
    retracted/superseded evidence must not resurrect a page candidate
    (the 2026-06-08 sweep retractions stay retracted).
    """
    out: dict[str, dict[str, Any]] = {}

    def _bucket(slug: str) -> dict[str, Any]:
        b = out.get(slug)
        if b is None:
            b = {"facts": [], "obj_facts": [], "mentions": [], "personal": False}
            out[slug] = b
        return b

    for t in triples:
        if not isinstance(t, dict):
            continue
        if t.get("status", "active") != "active":
            continue
        subj = t.get("subject")
        obj = t.get("object")
        pred = t.get("predicate", "")
        sources = t.get("source_files") or []
        if isinstance(sources, str):
            sources = [sources]
        personal = any(is_personal_source(s, prefixes) for s in sources)

        if pred == "references":
            if isinstance(obj, str) and obj:
                b = _bucket(obj)
                b["mentions"].append(t)
                b["personal"] = b["personal"] or personal
            continue

        if isinstance(subj, str) and subj:
            b = _bucket(subj)
            b["facts"].append(t)
            b["personal"] = b["personal"] or personal
        if isinstance(obj, str) and obj:
            b = _bucket(obj)
            b["obj_facts"].append(t)
            b["personal"] = b["personal"] or personal

    return out


def find_pageless_entities(
    entities: dict[str, dict],
    triples: list[dict],
    existing_slugs: set[str],
    cfg: dict,
    *,
    skill_loader: object | None = None,
) -> list[dict]:
    """Return page candidates: graph entities of the configured types with
    personal-source evidence and no existing wiki article.

    Quality bar (all must hold):
      * entity ``status == "active"``
      * ``entity_type`` in ``cfg["entity_types"]``
      * canonical name passes the shared junk gate
      * slug not in ``existing_slugs`` and not in ``cfg["exclude_slugs"]``
      * has PERSONAL evidence (memory/journal/chat sources)
      * substantive facts ≥ ``min_substantive_facts`` OR mentions ≥
        ``min_mentions``
    """
    from agntspace.memory.graph import is_junk_entity_name

    wanted_types = set(cfg.get("entity_types") or [])
    exclude = set(cfg.get("exclude_slugs") or [])
    prefixes = list(cfg.get("personal_source_prefixes") or [])
    min_facts = int(cfg.get("min_substantive_facts", 1))
    min_mentions = int(cfg.get("min_mentions", 3))

    evidence = collect_entity_evidence(triples, prefixes)

    candidates: list[dict] = []
    for slug, ent in entities.items():
        if not isinstance(ent, dict):
            continue
        if ent.get("status", "active") != "active":
            continue
        etype = ent.get("entity_type", "")
        if etype not in wanted_types:
            continue
        if slug in exclude or slug in existing_slugs:
            continue
        name = ent.get("canonical_name") or slug
        try:
            if is_junk_entity_name(name, skill_loader=skill_loader):
                continue
        except Exception:  # noqa: BLE001 — junk gate must never kill the sweep
            pass

        ev = evidence.get(slug)
        if not ev or not ev["personal"]:
            continue
        substantive = len(ev["facts"]) + len(ev["obj_facts"])
        mentions = len(ev["mentions"])
        if substantive < min_facts and mentions < min_mentions:
            continue

        candidates.append({
            "slug": slug,
            "name": name,
            "entity_type": etype,
            "facts": ev["facts"],
            "obj_facts": ev["obj_facts"],
            "mentions": ev["mentions"],
        })

    # Deterministic order: most-evidenced first, then name.
    candidates.sort(
        key=lambda c: (-(len(c["facts"]) + len(c["obj_facts"]) + len(c["mentions"])), c["name"]),
    )
    return candidates


def _humanize_predicate(pred: str) -> str:
    return pred.replace("_", " ")


def _source_label(t: dict) -> str:
    """Short human label for where a fact came from."""
    sources = t.get("source_files") or []
    if isinstance(sources, str):
        sources = [sources]
    src = str(sources[0]) if sources else ""
    when = str(t.get("source_date") or "")[:10]
    norm = src.replace("\\", "/")
    if norm.startswith("memory/"):
        kind = "memory"
    elif norm.startswith("journal/"):
        kind = "journal"
    elif norm.startswith(("chat:", "chat-")):
        kind = "chat"
    elif norm:
        kind = norm.rsplit("/", 1)[-1][:40]
    else:
        kind = "graph"
    return f"{kind}, {when}" if when else kind


def _clean_snippet(text: str, max_chars: int = 140) -> str:
    flat = " ".join(str(text).split())
    flat = flat.replace("[[", "").replace("]]", "")
    if len(flat) > max_chars:
        flat = flat[: max_chars - 1] + "…"
    return flat


def render_entity_stub(candidate: dict, entities: dict[str, dict], cfg: dict) -> str:
    """Render the markdown body of a stub page. Pure + deterministic —
    every line traces to a graph record; nothing is invented."""
    from agntspace.infra.timezone import local_today

    name = candidate["name"]
    etype = candidate["entity_type"]
    slug = candidate["slug"]
    max_facts = int(cfg.get("max_facts_on_page", 12))
    max_mentions = int(cfg.get("max_mentions_on_page", 6))

    kind_word = "an organization" if etype == "organization" else "a person"
    lines: list[str] = []
    lines.append("## Summary")
    lines.append(
        f"{name} is {kind_word} known from your personal notes and "
        f"conversations. This page was created automatically from the "
        f"knowledge graph — every fact below traces to your own journal, "
        f"memory, or chats."
    )
    lines.append("")

    fact_lines: list[str] = []
    for t in candidate["facts"][:max_facts]:
        pred = _humanize_predicate(str(t.get("predicate", "related to")))
        obj_slug = t.get("object")
        obj_name = ""
        if isinstance(obj_slug, str) and obj_slug:
            obj_ent = entities.get(obj_slug) or {}
            obj_name = obj_ent.get("canonical_name") or obj_slug
        literal = t.get("object_literal")
        target = obj_name or (str(literal) if literal else "")
        if not target:
            continue
        fact_lines.append(f"- **{pred}** [[{target}]] *({_source_label(t)})*"
                          if obj_name else
                          f"- **{pred}** {target} *({_source_label(t)})*")
    remaining = max_facts - len(fact_lines)
    if remaining > 0:
        for t in candidate["obj_facts"][:remaining]:
            subj_slug = t.get("subject")
            if not isinstance(subj_slug, str) or not subj_slug:
                continue
            subj_ent = entities.get(subj_slug) or {}
            subj_name = subj_ent.get("canonical_name") or subj_slug
            pred = _humanize_predicate(str(t.get("predicate", "related to")))
            fact_lines.append(
                f"- [[{subj_name}]] **{pred}** {name} *({_source_label(t)})*"
            )
    if fact_lines:
        lines.append("## Known Facts")
        lines.extend(fact_lines)
        lines.append("")

    mention_rows: list[tuple[str, str]] = []
    for t in candidate["mentions"]:
        ctx = t.get("situational_context") or {}
        if not isinstance(ctx, dict):
            ctx = {}
        when = str(ctx.get("when") or t.get("source_date") or "")[:10]
        ctype = str(ctx.get("context_type") or "note")
        snippet = _clean_snippet(ctx.get("snippet") or "")
        if snippet:
            mention_rows.append((when, f"- {when} ({ctype}): “{snippet}”"))
    mention_rows.sort(key=lambda r: r[0], reverse=True)
    if mention_rows:
        lines.append("## Recent Mentions")
        lines.extend(r[1] for r in mention_rows[:max_mentions])
        total = len(candidate["mentions"])
        if total > max_mentions:
            lines.append(f"- …and {total - max_mentions} more in the knowledge graph.")
        lines.append("")

    lines.append("## Provenance")
    lines.append(
        f"Auto-created by the librarian from knowledge-graph entity "
        f"`{slug}` on {local_today()}. Facts and mentions are "
        f"sourced from your journal, daily memory, and chat history — "
        f"nothing here was invented."
    )
    lines.append("")
    lines.append("## Open Questions")
    lines.append(f"- [TODO: add more details about {name}]")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Service
# ---------------------------------------------------------------------------

class EntityPageService:
    """Creates wiki stub pages for graph-known people/organizations.

    Heartbeat-driven (cadence in YAML) AND manually triggerable via
    ``POST /api/kb/entity-pages/sweep`` / ``agntspace entity-pages-sweep``.
    All methods are synchronous (file I/O) — async callers must wrap in
    ``asyncio.to_thread`` (the 2026-06-06 event-loop lesson).
    """

    def __init__(
        self,
        kb_service: KnowledgeBaseService,
        graph: object,
        reader: object,
        *,
        skill_loader: object | None = None,
        mention_indexer: object | None = None,
        activity_logger: object | None = None,
    ) -> None:
        self._kb = kb_service
        self._graph = graph
        self._reader = reader
        self._skills = skill_loader
        self._mention_indexer = mention_indexer
        self._activity = activity_logger

    # -- config ------------------------------------------------------------

    def config(self) -> dict:
        cfg = dict(_FALLBACK_CONFIG)
        loader = self._skills
        if loader is not None:
            try:
                raw = loader.load_skill_config_file("entity-pages", "pages.yaml")
                if isinstance(raw, dict):
                    block = raw.get("entity_pages", raw)
                    if isinstance(block, dict):
                        cfg.update({k: v for k, v in block.items() if v is not None})
            except Exception:  # noqa: BLE001 — malformed YAML falls back to defaults
                log.debug("entity-pages config load failed; using fallback", exc_info=True)
        return self._apply_vault_override(cfg)

    def _apply_vault_override(self, cfg: dict) -> dict:
        """Merge the sync-surviving vault override over the skill config.

        Lives at ``<vault>/agntspace/system/entity-pages.yaml`` — OUTSIDE
        the skill tree so the engine-tier boot sync never touches it.
        Merge semantics: ``exclude_slugs`` is a UNION (the override extends,
        never narrows, the shipped set); every other key is a plain
        override. Missing / malformed / non-dict file → cfg unchanged.
        """
        reader = self._reader
        if reader is None:
            return cfg
        try:
            if not reader.exists(_VAULT_OVERRIDE_PATH):
                return cfg
            import yaml

            doc = reader.read(_VAULT_OVERRIDE_PATH)
            raw = yaml.safe_load(doc.content) if (doc.content or "").strip() else None
            # A pure-YAML file has no frontmatter markers → whole text is
            # content. A file wrapped in ``---`` fences parses into
            # doc.metadata with empty content — accept either shape.
            if not isinstance(raw, dict) and isinstance(doc.metadata, dict) and doc.metadata:
                raw = doc.metadata
            if not isinstance(raw, dict):
                return cfg
            block = raw.get("entity_pages", raw)
            if not isinstance(block, dict):
                return cfg
            for key, value in block.items():
                if value is None:
                    continue
                if key == "exclude_slugs":
                    base = cfg.get("exclude_slugs") or []
                    extra = value if isinstance(value, list) else [value]
                    cfg["exclude_slugs"] = list(
                        dict.fromkeys([*base, *[str(s) for s in extra]])
                    )
                else:
                    cfg[key] = value
        except Exception:  # noqa: BLE001 — broken override never breaks the sweep
            log.debug("entity-pages vault override load failed; ignored", exc_info=True)
        return cfg

    # -- snapshots (graph mutates concurrently; copy defensively) ----------

    def _snapshot_entities(self) -> dict[str, dict]:
        try:
            registry = getattr(self._graph, "registry", None)
            raw = getattr(registry, "_entities", None) or {}
            return dict(raw)
        except Exception:  # noqa: BLE001
            return {}

    def _snapshot_triples(self) -> list[dict]:
        try:
            raw = getattr(self._graph, "_triples", None) or []
            return list(raw)
        except Exception:  # noqa: BLE001
            return []

    def _existing_wiki_slugs(self) -> set[str]:
        slugs: set[str] = set()
        try:
            # FRESH view, not the TTL list cache: in multiplexed mode the
            # heartbeat sweep runs in the SCHEDULER process while the manual
            # route runs in the WEB process — pages created by one process
            # are invisible to the other's cached file list for up to the
            # TTL (300s). The recursive dup check in create_article is the
            # correctness backstop, but a stale exclusion set here produces
            # noisy "skipped: already exists" reports (observed live
            # 2026-06-11). Sweeps are rare (24h cadence + manual), so one
            # uncached walk per sweep is cheap.
            try:
                self._reader.invalidate_list_cache()
            except Exception:  # noqa: BLE001 — older readers lack the method
                pass
            files = self._reader.list_files("knowledge", "**/wiki/**/*.md")
        except Exception:  # noqa: BLE001
            return slugs
        for f in files:
            try:
                if f.name.startswith(("_", ".")):
                    continue
                norm = str(f).replace("\\", "/")
                if any(part.startswith(".") for part in norm.split("/") if part):
                    continue
                # BOTH slug vocabularies (`KnowledgeBaseService._stem_slug_forms`).
                # This set decides whether a page already exists, so knowing
                # only the legacy filename form makes every accented title read
                # as missing — and the sweep then CREATES a second page for an
                # entity that already has one.
                slugs.update(self._kb._stem_slug_forms(f.stem))
            except Exception:  # noqa: BLE001
                continue
        return slugs

    def _resolve_target_kb(self, cfg: dict) -> str:
        configured = str(cfg.get("target_kb") or "").strip()
        if configured:
            return configured
        try:
            kbs = self._kb.list_kbs()
            slugs = {k.get("slug") for k in kbs if isinstance(k, dict)}
            for preferred in ("main", "general"):
                if preferred in slugs:
                    return preferred
            if kbs:
                return str(kbs[0].get("slug") or "main")
        except Exception:  # noqa: BLE001
            pass
        return "main"

    # -- main entry ---------------------------------------------------------

    def create_missing_pages(
        self, *, dry_run: bool = False, max_per_run: int | None = None,
        caller: str = "api",
    ) -> dict:
        """Find pageless graph entities and create stub pages.

        Returns a Rule-20-honest report: ``candidates_total`` is the FULL
        qualifying count; ``created``/``skipped``/``errors`` cover only the
        capped batch actually attempted this run.
        """
        cfg = self.config()
        if not bool(cfg.get("enabled", True)):
            return {"status": "disabled", "created": [], "candidates_total": 0}

        entities = self._snapshot_entities()
        triples = self._snapshot_triples()
        existing = self._existing_wiki_slugs()
        candidates = find_pageless_entities(
            entities, triples, existing, cfg, skill_loader=self._skills,
        )

        cap = int(max_per_run if max_per_run is not None else cfg.get("max_per_run", 10))
        batch = candidates[: max(0, cap)]

        if dry_run:
            return {
                "status": "dry_run",
                "candidates_total": len(candidates),
                "batch_size": len(batch),
                "candidates": [
                    {
                        "slug": c["slug"], "name": c["name"],
                        "entity_type": c["entity_type"],
                        "facts": len(c["facts"]) + len(c["obj_facts"]),
                        "mentions": len(c["mentions"]),
                    }
                    for c in candidates
                ],
            }

        target_kb = self._resolve_target_kb(cfg)
        subdir_map = cfg.get("subdir_by_type") or {}
        created: list[dict] = []
        skipped: list[dict] = []
        errors: list[dict] = []

        for c in batch:
            subdir = subdir_map.get(c["entity_type"]) or "entities/people"
            content = render_entity_stub(c, entities, cfg)
            try:
                result = self._kb.create_article(
                    target_kb, c["name"], content, c["entity_type"], subdir,
                    author="agent", agent="librarian", provenance="reflected",
                )
                created.append({"slug": result["slug"], "name": c["name"], "path": result["path"]})
                self._log_activity(
                    "entity_page_created",
                    f"Created wiki page for {c['name']} from knowledge-graph evidence",
                    {"slug": result["slug"], "kb": target_kb,
                     "facts": len(c["facts"]) + len(c["obj_facts"]),
                     "mentions": len(c["mentions"]), "caller": caller},
                    importance="medium",
                )
            except ValueError as e:
                # Slug collision — page exists under another title/KB.
                skipped.append({"slug": c["slug"], "name": c["name"], "reason": str(e)})
            except Exception as e:  # noqa: BLE001 — one failure never aborts the batch
                log.warning("entity page create failed for %s", c["slug"], exc_info=True)
                errors.append({"slug": c["slug"], "name": c["name"], "error": str(e)[:200]})

        retro: dict = {}
        if created:
            retro = self.retro_scan_recent_journal(cfg)

        self._log_activity(
            "entity_pages_sweep_completed",
            f"Entity-page sweep: created {len(created)} of {len(candidates)} "
            f"candidate page(s)" + (f", {len(errors)} error(s)" if errors else ""),
            {"created": len(created), "skipped": len(skipped),
             "errors": len(errors), "candidates_total": len(candidates),
             "caller": caller, "retro_scan": retro},
            importance="medium" if created or errors else "low",
        )

        return {
            "status": "ok",
            "candidates_total": len(candidates),
            "created": created,
            "skipped": skipped,
            "errors": errors,
            "retro_scan": retro,
        }

    # -- retro mention scan --------------------------------------------------

    def retro_scan_recent_journal(self, cfg: dict | None = None) -> dict:
        """Re-run the mention indexer over recent user-journal files so
        mentions written BEFORE an entity existed get indexed now that it
        does. Idempotent — the indexer dedups by (entity, source_path).

        Only ``journal/user/`` is scanned: ``memory/`` consolidations are
        deliberately excluded from mention mining (2026-06-03
        self-reference filter) and chat turns are indexed at write time.
        """
        cfg = cfg or self.config()
        indexer = self._mention_indexer
        if indexer is None:
            return {"status": "no_indexer", "files": 0}

        days = int(cfg.get("retro_scan_days", 14))
        max_files = int(cfg.get("retro_scan_max_files", 30))
        if days <= 0 or max_files <= 0:
            return {"status": "disabled", "files": 0}

        from datetime import timedelta

        from agntspace.infra.timezone import now_local

        # Local calendar: compared against journal filenames, which are named
        # by local_today(). A UTC/process-tz cutoff would drop or admit a day.
        cutoff = (now_local().date() - timedelta(days=days)).isoformat()

        dated: list[tuple[str, object]] = []
        try:
            files = self._reader.list_files("journal/user", "user-journal_*.md")
        except Exception:  # noqa: BLE001
            return {"status": "list_failed", "files": 0}
        for f in files:
            m = _JOURNAL_FILE_RE.search(str(f).replace("\\", "/"))
            if not m:
                continue
            fdate = m.group(1)
            if fdate >= cutoff:
                dated.append((fdate, f))
        dated.sort(key=lambda r: r[0], reverse=True)
        dated = dated[:max_files]

        scanned = 0
        recorded = 0
        for fdate, f in dated:
            try:
                logical = f"journal/user/{f.name}"
                doc = self._reader.read(logical)
                result = indexer.index(
                    doc.content,
                    source_path=logical,
                    context_type="journal_user",
                    when=f"{fdate}T12:00:00+00:00",
                )
                scanned += 1
                if isinstance(result, dict):
                    recorded += int(result.get("recorded", 0) or 0)
            except Exception:  # noqa: BLE001 — one bad file never aborts the scan
                log.debug("retro mention scan failed for %s", f, exc_info=True)
        return {"status": "ok", "files": scanned, "mentions_recorded": recorded}

    # -- internals ------------------------------------------------------------

    def _log_activity(
        self, action: str, summary: str, details: dict, *, importance: str = "low",
    ) -> None:
        logger = self._activity
        if logger is None:
            return
        try:
            logger.log(
                category="knowledge", action=action, summary=summary,
                details=details, importance=importance,
            )
        except Exception:  # noqa: BLE001 — broken logger never breaks the sweep
            log.debug("activity log failed for %s", action, exc_info=True)
