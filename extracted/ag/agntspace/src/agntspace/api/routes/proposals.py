"""Unified proposal inbox — aggregates EVERY substrate's pending agent
proposals into ONE feed so the user has a single triage surface.

Implements **Rule 21**: every gap the agent observes becomes a
user-reviewable proposal. Without a unified inbox, proposals scatter
across 8+ different review pages (taxonomy / skills sync / skill drafts
/ memory dream-review / reflection / relationship / trust domains /
agent action plan), each requiring the user to know it exists.

This module READS from each substrate's existing review surface and
returns a uniform-shape ``Proposal`` dict per item. Approve / reject
remain on the per-substrate endpoints — the inbox is a discoverability
layer, not a duplicate write path.

**Uniform proposal shape** (``Proposal`` dict):

    {
        "id": "<substrate>:<inner_id>",
        "kind": "taxonomy" | "skill_draft" | "skill_sync" |
                "dream_belief" | "rejected_belief" | "reflection_pending" |
                "relationship_pending" | "trust_domain" | "memory_pending"
                | "agent_action_plan",
        "title": "Human-readable one-liner",
        "summary": "Longer description / rationale",
        "severity": "low" | "medium" | "high",
        "created_at": "<iso8601>",
        "approve_url": "POST /api/.../approve",
        "reject_url":  "POST /api/.../reject" | "",
        "dismiss_url": "POST /api/.../dismiss" | ""  (optional;
            only present for substrates with a 3-state state machine
            where dismiss = "seen, no signal" — distinct from reject
            which carries a quality grade. research_update is the
            canonical example; most kinds omit this field),
        "deep_link":   "/memory?layer=dreams" (UI route that opens the
            record itself — never a bare module that opens a default view),
        "payload": { ... substrate-specific raw object ... },
    }

The kinds field maps onto the Rule 21 capability table 1:1.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from fastapi import APIRouter, HTTPException, Request

from agntspace.automation.proposal_semantics import annotate_proposal_semantics

log = logging.getLogger(__name__)

router = APIRouter(prefix="/proposals", tags=["proposals"])


def _app_link(path: str, **params: str) -> str:
    """An in-app UI address with its query, URL-encoded, empty values dropped.

    A deep link must name the record it is about (2026-10-02). The bare module
    routes these loaders used to emit (`/memory`, `/journal`, `/agents`)
    opened a DEFAULT view — the Daily tab, today's journal, the agent cards —
    so "Detail" on a dated or review-queue proposal showed something else.
    """
    query = urlencode({k: v for k, v in params.items() if v})
    return f"{path}?{query}" if query else path


# Belief review queues (dream / rejected / stale / redundant) live on the
# memory page's Dreams tab; plain /memory opens the Daily tab.
_DREAMS_REVIEW_LINK = "/memory?layer=dreams"


# ── Helper: each loader returns list[Proposal]. Failure of one loader
#    must NOT block the rest — Rule 17/21 substrate independence.


def _safe_iso(value: Any) -> str:
    if isinstance(value, str) and value:
        return value
    return ""


def _load_taxonomy_proposals(vault_dir: Path) -> list[dict[str, Any]]:
    """Pending taxonomy node proposals. ``taxonomy_proposals`` already
    persists these to disk so this is a cheap directory scan."""
    try:
        from agntspace.kb.taxonomy_proposals import list_pending
    except Exception:
        return []
    try:
        items = list_pending(vault_dir)
    except Exception:
        log.debug("taxonomy proposals load failed", exc_info=True)
        return []
    out: list[dict[str, Any]] = []
    for p in items:
        article_count = 0
        # Auto-detected proposals from the orphan detector carry their
        # article count in the rationale prefix; parse defensively.
        try:
            import re as _re
            m = _re.search(r"^(\d+) articles", p.rationale or "")
            if m:
                article_count = int(m.group(1))
        except Exception:
            pass
        title = (
            f"Add taxonomy node: {p.path}"
            + (f" ({article_count} articles)" if article_count else "")
        )
        severity = "high" if article_count >= 50 else (
            "medium" if article_count >= 5 else "low"
        )
        out.append({
            "id": f"taxonomy:{p.proposal_id}",
            "kind": "taxonomy",
            "title": title,
            "summary": (p.rationale or p.description or "")[:600],
            "severity": severity,
            "created_at": _safe_iso(p.created_at),
            "approve_url": f"/api/wiki/taxonomy/proposals/{p.proposal_id}/approve",
            "reject_url":  f"/api/wiki/taxonomy/proposals/{p.proposal_id}/reject",
            "deep_link":   "/wiki",
            "payload": p.to_dict(),
        })
    return out


def _load_skill_drafts(vault_dir: Path) -> list[dict[str, Any]]:
    """Pending skill drafts that the healer agent created. Lives at
    ``<vault>/agntspace/system/skills/pending/<slug>/SKILL.md``."""
    out: list[dict[str, Any]] = []
    pending_dir = vault_dir / "agntspace" / "system" / "skills" / "pending"
    if not pending_dir.is_dir():
        return out
    for skill_dir in sorted(pending_dir.iterdir()):
        if not skill_dir.is_dir():
            continue
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.is_file():
            continue
        try:
            text = skill_md.read_text(encoding="utf-8")
        except Exception:
            continue
        # Pull title from frontmatter (or fall back to dirname).
        title_match = ""
        for line in text.splitlines()[:30]:
            if line.startswith("title:"):
                title_match = line.split(":", 1)[1].strip().strip('"').strip("'")
                break
        try:
            mtime = datetime.fromtimestamp(
                skill_md.stat().st_mtime, UTC,
            ).isoformat()
        except Exception:
            mtime = ""
        out.append({
            "id": f"skill_draft:{skill_dir.name}",
            "kind": "skill_draft",
            "title": f"New skill draft: {title_match or skill_dir.name}",
            "summary": (
                "Healer agent drafted a new skill. Approve to promote "
                "from pending/ to active vault skills."
            ),
            "severity": "medium",
            "created_at": mtime,
            "approve_url": "/api/orchestrator/simulate/proposals/approve-skill",
            "reject_url":  "/api/orchestrator/simulate/proposals/reject-skill",
            # The route reads `skill`, not `slug`. A page that guessed the
            # field name posted `{slug}` and the inbox posted nothing; both
            # are a 422. The body rides on the row so every caller sends it.
            "approve_body": {"skill": skill_dir.name},
            "reject_body": {"skill": skill_dir.name},
            "deep_link":   _app_link("/agents", view="simulate"),
            "payload": {
                "slug": skill_dir.name,
                "title": title_match,
                "path": str(skill_md.relative_to(vault_dir)).replace("\\", "/"),
            },
        })
    return out


# Plain literals so the UI-parity guard can read them (tests/arch/test_ui_parity.py).
_SKILL_REVISION_APPROVE = "/api/skill-revisions/{skill}/approve"
_SKILL_REVISION_REJECT = "/api/skill-revisions/{skill}/reject"


def _load_lesson_gap(vault_dir: Path) -> list[dict[str, Any]]:
    """Repeated CI failures no lesson names. Each card carries a drafted
    lesson (the facts filled in), which the preview opens in full."""
    from urllib.parse import urlencode

    from agntspace.agent_runs.continuous import identity
    from agntspace.vault.paths import VaultPaths

    rows = _load_capability_proposals(vault_dir, "lesson-gap")
    paths = VaultPaths(vault_dir)
    out: list[dict[str, Any]] = []
    for row in rows:
        proposal_id = str(row["id"]).split(":", 1)[1]
        logical = str((row.get("payload") or {}).get("payload", {}).get("preview_path") or "")
        if not logical:
            out.append(row)
            continue
        try:
            row["excerpt"] = _document_excerpt(paths.resolve(logical))
        except Exception:  # noqa: BLE001 — a card without its excerpt still opens
            row["excerpt"] = ""
        row["preview_url"] = f"/api/proposals/lesson_gap:{proposal_id}/preview"
        evidence = row["payload"].get("payload") or {}
        if evidence.get("key") and evidence.get("repo"):
            row["payload"]["learning_url"] = "/agent-runs?" + urlencode({
                "view": "learning", "repo": evidence["repo"], "case": identity(evidence["key"]),
            })
        # The preview route reads the file to open from the row's own payload.
        row["payload"] = {**row["payload"], "preview_path": logical}
        out.append(row)
    return out


def _load_skill_revisions(vault_dir: Path) -> list[dict[str, Any]]:
    """Drafted revisions of skills from their open notes (``/note``, ARMS
    Phase 5). Each lives at ``system/skill-revisions/<skill>/`` as the revised
    SKILL.md plus ``revision.json`` (the notes it applies)."""
    import json

    out: list[dict[str, Any]] = []
    root = vault_dir / "agntspace" / "system" / "skill-revisions"
    if not root.is_dir():
        return out
    for rev_dir in sorted(root.iterdir()):
        meta_file, skill_md = rev_dir / "revision.json", rev_dir / "SKILL.md"
        if not (meta_file.is_file() and skill_md.is_file()):
            continue
        try:
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        name = str(meta.get("skill") or rev_dir.name)
        notes = [str(n) for n in meta.get("notes") or []]
        listed = "; ".join(f"{i}) {n}" for i, n in enumerate(notes, 1))
        out.append({
            "id": f"skill_revision:{name}",
            "kind": "skill_revision",
            "title": f"Skill revision: {name}",
            "summary": f"Applies {len(notes)} note{'s' if len(notes) != 1 else ''} to the skill: {_clip(listed, 300)}",
            "excerpt": _document_excerpt(skill_md),
            "preview_url": f"/api/proposals/skill_revision:{name}/preview",
            "severity": "medium",
            "created_at": str(meta.get("created_at") or ""),
            "approve_url": _SKILL_REVISION_APPROVE.format(skill=name),
            "reject_url": _SKILL_REVISION_REJECT.format(skill=name),
            "deep_link": _app_link("/skills", skill=name),
            "payload": {
                "skill": name,
                "notes": notes,
                "model": str(meta.get("model") or ""),
                "preview_path": f"system/skill-revisions/{name}/SKILL.md",
            },
        })
    return out


def _load_skill_sync_pending(vault_dir: Path) -> list[dict[str, Any]]:
    """Pending skill upgrade decisions from the hybrid defaults sync.
    Each entry is a per-file change waiting for accept/keep-mine."""
    out: list[dict[str, Any]] = []
    pending_path = (
        vault_dir / "agntspace" / "system" / "skills" / ".pending-upgrades.json"
    )
    if not pending_path.is_file():
        return out
    try:
        import json
        data = json.loads(pending_path.read_text(encoding="utf-8")) or {}
    except Exception:
        log.debug("skill-sync pending load failed", exc_info=True)
        return out
    if not isinstance(data, dict):
        return out
    for path, entry in data.items():
        if not isinstance(entry, dict):
            continue
        classification = entry.get("classification") or "behavior"
        vault_edited = bool(entry.get("vault_edited"))
        severity = "low" if classification == "additive" else "medium"
        if classification == "safety":
            severity = "high"
        out.append({
            "id": f"skill_sync:{path}",
            "kind": "skill_sync",
            "title": f"Skill upgrade pending: {path}",
            "summary": (
                f"Classification: {classification}"
                + (" — your local edits will be overwritten if accepted"
                   if vault_edited else "")
            ),
            "severity": severity,
            "created_at": entry.get("detected_at") or "",
            "approve_url": "/api/skills/sync/accept",
            "reject_url":  "/api/skills/sync/keep-mine",
            # Both routes require `{path}`. A bare POST is a 422, which the
            # inbox rendered as "Action failed — 422" because the validation
            # list was dropped. The path rides on the row; callers post it.
            "approve_body": {"path": path},
            "reject_body": {"path": path},
            "deep_link":   "/skills/sync",
            "payload": {
                "path": path,
                "classification": classification,
                "vault_edited": vault_edited,
            },
        })
    return out


def _load_dream_review(graph) -> list[dict[str, Any]]:
    """High-importance auto-extracted memory beliefs awaiting user
    review. Reads from ``KnowledgeGraph.dream_review_queue()``.

    # arch:debt — cannot declare `kind_total` (see `_KIND_TOTAL_FIELD`).
    # The four graph-backed queues below build the full candidate list and
    # slice it away inside the graph, so the true count exists but is never
    # returned. At exactly `limit` rows this kind's count understates. Fixing
    # it means a return-shape change on methods with ~40 test call sites
    # (incl. the queue cache) — tracked in tasks/todo.md, not smuggled into
    # a count fix.
    """
    if graph is None or not hasattr(graph, "dream_review_queue"):
        return []
    try:
        items = graph.dream_review_queue(
            min_effective_weight=0.5, limit=_DREAM_REVIEW_LIMIT,
        )
    except Exception:
        log.debug("dream review queue load failed", exc_info=True)
        return []
    out: list[dict[str, Any]] = []
    for triple in items:
        if not isinstance(triple, dict):
            continue
        triple_id = triple.get("id")
        if triple_id is None:
            continue
        s = triple.get("subject_display") or triple.get("subject") or "?"
        p = triple.get("predicate") or "?"
        o = triple.get("object_display") or triple.get("object") or "?"
        weight = float(triple.get("effective_weight", 0.0))
        severity = "high" if weight >= 0.85 else "medium"
        out.append({
            "id": f"dream_belief:{triple_id}",
            "kind": "dream_belief",
            "title": f"New belief: {s} {p} {o}",
            "summary": (
                f"Effective weight: {weight:.2f}. Auto-extracted by the "
                f"dream consolidation phase. Approve to mark verified."
            ),
            "severity": severity,
            "created_at": triple.get("last_verified") or triple.get("source_date") or "",
            "approve_url": f"/api/memory/dream-review/{triple_id}/confirm",
            "reject_url":  f"/api/memory/dream-review/{triple_id}/reject",
            "deep_link":   _DREAMS_REVIEW_LINK,
            "payload": triple,
        })
    _stamp_if_truncated(out, len(items), _DREAM_REVIEW_LIMIT)
    return out


def _load_rejected_beliefs(graph) -> list[dict[str, Any]]:
    """Beliefs the REM dream phase rejected — user can restore if they
    disagree with the rejection."""
    if graph is None or not hasattr(graph, "list_rejected_hypotheses"):
        return []
    try:
        # arch:debt — no `kind_total`; same graph-queue gap as _load_dream_review.
        items = graph.list_rejected_hypotheses(limit=_REJECTED_BELIEF_LIMIT)
    except Exception:
        log.debug("rejected hypotheses load failed", exc_info=True)
        return []
    out: list[dict[str, Any]] = []
    for triple in items:
        if not isinstance(triple, dict):
            continue
        triple_id = triple.get("id")
        if triple_id is None:
            continue
        s = triple.get("subject_display") or triple.get("subject") or "?"
        p = triple.get("predicate") or "?"
        o = triple.get("object_display") or triple.get("object") or "?"
        reason = (triple.get("rejection_reason") or "")[:160]
        out.append({
            "id": f"rejected_belief:{triple_id}",
            "kind": "rejected_belief",
            "title": f"Rejected belief: {s} {p} {o}",
            "summary": f"Rejected because: {reason}" if reason else "Rejected by REM dream",
            "severity": "low",
            "created_at": triple.get("last_verified") or "",
            "approve_url": f"/api/memory/counterfactual/{triple_id}/restore",
            "reject_url":  "",
            "deep_link":   _DREAMS_REVIEW_LINK,
            "payload": triple,
        })
    _stamp_if_truncated(out, len(items), _REJECTED_BELIEF_LIMIT)
    return out


def _load_stale_review(graph) -> list[dict[str, Any]]:
    """Stale, low-weight, never-recalled neocortical beliefs the agent proposes
    FORGETTING (E3 governed-forgetting loop). Reads ``stale_review_queue``.
    Reuses the existing dream-review routes: REJECT retracts the triple
    (``reject_dream_belief``), APPROVE keeps + re-verifies it — so the human
    decides whether the agent forgets. Never surfaces user-confirmed facts."""
    if graph is None or not hasattr(graph, "stale_review_queue"):
        return []
    try:
        # arch:debt — no `kind_total`; same graph-queue gap as _load_dream_review.
        items = graph.stale_review_queue(
            max_effective_weight=0.15, min_age_days=180,
            limit=_STALE_REVIEW_LIMIT,
        )
    except Exception:
        log.debug("stale review queue load failed", exc_info=True)
        return []
    out: list[dict[str, Any]] = []
    for triple in items:
        if not isinstance(triple, dict):
            continue
        triple_id = triple.get("id")
        if triple_id is None:
            continue
        s = triple.get("subject") or "?"
        p = triple.get("predicate") or "?"
        o = triple.get("object") or "?"
        weight = float(triple.get("effective_weight", 0.0))
        age = triple.get("age_days")
        out.append({
            "id": f"stale_triple:{triple_id}",
            "kind": "stale_triple",
            "title": f"Forget stale belief? {s} {p} {o}",
            "summary": (
                f"Effective weight {weight:.3f}"
                + (f", ~{age}d since last verified" if age is not None else "")
                + ". Never recalled and not user-confirmed. "
                "Reject to retract it; approve to keep + re-verify."
            ),
            "severity": "low",
            "created_at": triple.get("last_verified") or "",
            # REJECT retracts (the forgetting action); APPROVE keeps + re-verifies.
            "approve_url": f"/api/memory/dream-review/{triple_id}/confirm",
            "reject_url":  f"/api/memory/dream-review/{triple_id}/reject",
            "deep_link":   _DREAMS_REVIEW_LINK,
            "payload": triple,
        })
    _stamp_if_truncated(out, len(items), _STALE_REVIEW_LIMIT)
    return out


def _load_redundant_edges(graph) -> list[dict[str, Any]]:
    """Generic ``related_to`` edges made redundant by a specific-predicate edge
    between the same endpoints (E3 structural merge → retract-the-redundant).
    Reads ``redundant_edge_review_queue``. REJECT retracts the redundant edge,
    APPROVE keeps + re-verifies it — same routes as the dream-review flow."""
    if graph is None or not hasattr(graph, "redundant_edge_review_queue"):
        return []
    try:
        # arch:debt — no `kind_total`; same graph-queue gap as _load_dream_review.
        items = graph.redundant_edge_review_queue(limit=_REDUNDANT_EDGE_LIMIT)
    except Exception:
        log.debug("redundant edge queue load failed", exc_info=True)
        return []
    out: list[dict[str, Any]] = []
    for triple in items:
        if not isinstance(triple, dict):
            continue
        triple_id = triple.get("id")
        if triple_id is None:
            continue
        s = triple.get("subject") or "?"
        o = triple.get("object") or "?"
        subsumed_by = triple.get("subsumed_by") or []
        via = ", ".join(str(p) for p in subsumed_by) or "a specific predicate"
        out.append({
            "id": f"redundant_edge:{triple_id}",
            "kind": "redundant_edge",
            "title": f"Redundant link? {s} related to {o}",
            "summary": (
                f"A generic 'related to' edge duplicates the specific '{via}' "
                f"edge between {s} and {o}. Reject to retract the redundant "
                "generic edge; approve to keep + re-verify it."
            ),
            "severity": "low",
            "created_at": "",
            # REJECT retracts the redundant edge; APPROVE keeps + re-verifies.
            "approve_url": f"/api/memory/dream-review/{triple_id}/confirm",
            "reject_url":  f"/api/memory/dream-review/{triple_id}/reject",
            "deep_link":   _DREAMS_REVIEW_LINK,
            "payload": triple,
        })
    _stamp_if_truncated(out, len(items), _REDUNDANT_EDGE_LIMIT)
    return out


def _frontmatter_status(path: Path) -> str:
    """The ``status:`` of a vault markdown file, or "" when absent.

    Reads only the frontmatter block — these loaders run on every inbox
    fetch, and a reflection body is far larger than the field we need.
    Parsed as YAML rather than regexed so a quoted or oddly-spaced value
    reads the same way the writer emitted it.
    """
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            if fh.readline().strip() != "---":
                return ""
            block: list[str] = []
            for _ in range(60):  # frontmatter is small; never scan a whole file
                line = fh.readline()
                if not line or line.strip() == "---":
                    break
                block.append(line)
    except OSError:
        return ""
    try:
        import yaml

        meta = yaml.safe_load("".join(block))
    except Exception:
        return ""
    if not isinstance(meta, dict):
        return ""
    return str(meta.get("status") or "").strip().lower()


def _is_pending(path: Path) -> bool:
    """Pending means "not yet decided".

    An ABSENT status counts as pending: the reflection writer stamps
    ``status: pending`` today, but treating a missing field as decided
    would silently swallow anything written before it did.
    """
    return _frontmatter_status(path) in ("", "pending")


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def _capped(
    files: list[Path], cap: int | None
) -> tuple[list[Path], int]:
    """Newest-first, trimmed to ``cap``. Returns (shown, true_total).

    Ordered by MTIME, not filename. Two reasons, both observed live:

      * Filenames do not sort across families. ``weekly-reflection_*`` sorts
        above ``daily-reflection_*`` for any date, so a name-ordered cap of 5
        showed five weeklies and hid all 86 pending dailies — permanently,
        since the ordering never changes.
      * The aggregator re-sorts the whole inbox by ``created_at`` (which IS
        the mtime), so a differently-keyed cap picks a different five than
        the ones the inbox would have shown first. Same key, no surprise.

    The true total is computed BEFORE the slice and returned separately —
    never ``len(shown)`` after it, which is the silent-cap bug Rule 20 names.
    """
    ordered = sorted(files, key=lambda p: (_mtime(p), p.name), reverse=True)
    total = len(ordered)
    return (ordered[:cap] if cap else ordered), total


# The field a capped loader stamps on every row it returns, carrying the
# count BEFORE the slice. Without it there is no way to tell a kind that has
# 5 pending from a kind that has 14 and is showing 5 — the rows look
# identical — so `_true_counts` would report the cap as the count. That is
# the Rule-20 silent cap, and it shipped: a vault with 14 pending
# reflections showed "5 ALL PENDING" on /proposals, and the number did not
# move when the user approved all five, because five more slid up behind
# them. The cap itself is correct and deliberate (see kinds.yaml); only the
# COUNT was wrong.
_KIND_TOTAL_FIELD = "kind_total"

# The counterpart for a loader that CANNOT declare its true total: the four
# graph-backed queues build the full candidate list and slice it away inside
# the graph, so at exactly `limit` rows their count is a LOWER BOUND. The
# `arch:debt` note on `_load_dream_review` says fixing that properly means a
# return-shape change across ~40 call sites, and it still does.
#
# What ships instead is honesty about it. A loader that might be truncated
# stamps this field, `_true_counts` collects the kinds, and the aggregate
# reports `exact: False` — so a reader can render "50+" instead of "50".
# Rule 20 forbids DISPLAYING a cap as a total; it does not require that every
# total be knowable. An unknowable one has to say so, which is what this is.
_KIND_INEXACT_FIELD = "kind_count_inexact"

# Read depth per graph-backed queue. They differ (50/20/30/30), so each
# loader passes its OWN limit to the truncation test — one shared constant
# would silently mark three of them at the wrong boundary.
_DREAM_REVIEW_LIMIT = 50      # arch:deterministic — read depth, dream-review queue
_REJECTED_BELIEF_LIMIT = 20   # arch:deterministic — read depth, counterfactual queue
_STALE_REVIEW_LIMIT = 30      # arch:deterministic — read depth, stale-belief queue
_REDUNDANT_EDGE_LIMIT = 30    # arch:deterministic — read depth, redundant-edge queue


def _stamp_if_truncated(rows: list[dict[str, Any]], raw_len: int, limit: int) -> None:
    """Mark every row of a possibly-truncated graph queue.

    Called with the RAW length the graph returned. ``raw_len == limit`` means
    the slice may have hidden more, so the kind's count is a lower bound.
    Stamped on the rows (not returned) because `_true_counts` only ever sees
    the flattened item list.
    """
    if raw_len < limit:
        return
    for r in rows:
        r[_KIND_INEXACT_FIELD] = True


def _true_counts(
    items: list[dict[str, Any]],
) -> tuple[dict[str, int], dict[str, int], dict[str, dict[str, Any]], list[str]]:
    """True per-kind and per-severity counts for a possibly-capped feed.

    Returns ``(by_kind, by_severity, capped, inexact_kinds)`` where
    ``by_kind`` counts what is PENDING, not what is in ``items``, and
    ``capped`` names each kind showing fewer rows than it has::

        {"reflection_pending": {"shown": 5, "total": 14, "severity": "medium"}}

    ``inexact_kinds`` names the kinds whose count is a LOWER BOUND — see
    :data:`_KIND_INEXACT_FIELD`. A capped kind is NOT inexact: it knows its
    total and merely shows fewer rows. The two are independent.

    Hidden rows are attributed to the severity their kind's visible rows
    share. Every capped loader assigns its kind ONE severity literal, so this
    is exact rather than an estimate — and when it stops being true, the
    mixed kind is left out of the severity roll-up and warns, because
    guessing a distribution would be inventing data (Rule 16).
    """
    by_kind: dict[str, int] = {}
    by_severity: dict[str, int] = {"high": 0, "medium": 0, "low": 0}
    shown_by_kind: dict[str, int] = {}
    severities_by_kind: dict[str, set[str]] = {}
    declared_total: dict[str, int] = {}
    inexact: set[str] = set()

    for it in items:
        k = it.get("kind") or "unknown"
        shown_by_kind[k] = shown_by_kind.get(k, 0) + 1
        if it.get(_KIND_INEXACT_FIELD):
            inexact.add(k)
        sev = it.get("severity") or "low"
        severities_by_kind.setdefault(k, set()).add(sev)
        if sev in by_severity:
            by_severity[sev] += 1
        declared = it.get(_KIND_TOTAL_FIELD)
        if isinstance(declared, int) and declared > declared_total.get(k, 0):
            declared_total[k] = declared

    capped: dict[str, dict[str, Any]] = {}
    for k, shown in shown_by_kind.items():
        # A declared total below the rows we hold would mean the loader
        # mis-reported; the rows are the floor either way.
        total = max(shown, declared_total.get(k, 0))
        by_kind[k] = total
        hidden = total - shown
        if hidden <= 0:
            continue
        kind_severities = severities_by_kind.get(k) or set()
        severity = next(iter(kind_severities)) if len(kind_severities) == 1 else ""
        capped[k] = {"shown": shown, "total": total, "severity": severity}
        if severity in by_severity:
            by_severity[severity] += hidden
        else:
            log.warning(
                "proposals: kind %r is capped but its visible rows carry %d "
                "different severities — %d hidden proposal(s) are counted in "
                "`total` but cannot be attributed to a severity facet",
                k, len(kind_severities), hidden,
            )

    return by_kind, by_severity, capped, sorted(inexact)


def _cap_note(shown: int, total: int, where: str) -> str:
    """The one sentence that keeps a capped list honest."""
    if total <= shown:
        return ""
    return f" Showing {shown} of {total} pending — review the rest on {where}."


def _load_reflection_pending(
    vault_dir: Path, cap: int | None = None
) -> list[dict[str, Any]]:
    """Pending daily/weekly reflections awaiting user approval.

    Reads ``journal/agnt/`` — where ``ReflectionService`` actually writes.
    This loader previously globbed ``memory/pending``, a directory that has
    never held a single reflection, so it returned zero rows on every run
    since it shipped and the kind never reached the inbox at all.

    Only genuinely-pending files surface: a live vault held 104 reflections
    of which 8 were already approved, and re-offering a decided reflection
    for approval is worse than not offering it.
    """
    from agntspace.vault.paths import VaultPaths

    agnt_dir = VaultPaths(vault_dir).resolve("journal/agnt")
    if not agnt_dir.is_dir():
        return []
    candidates = [
        f
        for pattern in ("daily-reflection*.md", "weekly-reflection*.md")
        for f in agnt_dir.glob(pattern)
        if _is_pending(f)
    ]
    shown, total = _capped(candidates, cap)
    note = _cap_note(len(shown), total, "/journal")

    out: list[dict[str, Any]] = []
    for f in shown:
        kind_label = "daily" if "daily" in f.name else "weekly"
        try:
            mtime = datetime.fromtimestamp(f.stat().st_mtime, UTC).isoformat()
        except Exception:
            mtime = ""
        # `kind_total` is what stops the aggregator counting the SLICE. See
        # `_KIND_TOTAL_FIELD` — a capped loader that omits it reports its cap
        # as its count, which is the bug this field exists to prevent.
        # The approve/reject routes take the reflection's OWN logical vault
        # path (`journal/agnt/<file>.md`) — the same value `list_reflections`
        # returns and the same one the /journal page posts. The router is
        # mounted at `/reflections` (plural); the singular form this loader
        # used to emit matched nothing.
        logical = f"journal/agnt/{f.name}"
        out.append({
            "id": f"reflection_pending:{f.stem}",
            "kind": "reflection_pending",
            "kind_total": total,
            # The DATE is what tells two of these apart. Without it five
            # pending reflections rendered five byte-identical titles above
            # five byte-identical summaries, so the inbox showed the same
            # card five times and the only way to learn which day each one
            # was about was to approve it and see what changed.
            "title": f"{kind_label.title()} reflection: {_pending_date(f.stem)}",
            "summary": (
                f"The agent drafted a {kind_label} reflection from your "
                f"recent activity. Approve to apply its MEMORY.md updates."
                + note
            ),
            "excerpt": _document_excerpt(f),
            "preview_url": f"/api/proposals/reflection_pending:{f.stem}/preview",
            "severity": "medium",
            "created_at": mtime,
            "approve_url": f"/api/reflections/{logical}/approve",
            "reject_url":  f"/api/reflections/{logical}/reject",
            "deep_link":   _app_link(
                "/journal",
                date=_pending_date(f.stem),
                tab="reflection" if kind_label == "daily" else "weekly_reflection",
            ),
            "payload": {
                "filename": f.name,
                "path": logical,
                "preview_path": logical,
                "kind": kind_label,
                "pending_total": total,
            },
        })
    return out


def _load_relationship_pending(vault_dir: Path) -> list[dict[str, Any]]:
    """Pending RELATIONSHIP.md evolution proposal."""
    f = vault_dir / "agntspace" / "memory" / "pending" / "relationship-evolution.md"
    if not f.is_file():
        return []
    # Phantom guard (2026-07-03): the approve endpoint rejects an empty file
    # with 400 "Pending evolution is empty", so an empty (or frontmatter-only)
    # pending file must NOT be surfaced as an approvable proposal — that's a
    # Rule-24 broken-user-action. Skip when the body has no real content.
    try:
        raw = f.read_text(encoding="utf-8")
        body = raw
        if raw.lstrip().startswith("---"):
            parts = raw.split("---", 2)
            body = parts[2] if len(parts) == 3 else raw
        if not body.strip():
            return []
    except Exception:
        return []
    try:
        mtime = datetime.fromtimestamp(f.stat().st_mtime, UTC).isoformat()
    except Exception:
        mtime = ""
    return [{
        "id": "relationship_pending:evolution",
        "kind": "relationship_pending",
        "title": "Relationship insights awaiting approval",
        "summary": (
            "Weekly evolution drafted updates to RELATIONSHIP.md based "
            "on observed activity patterns. Review + approve to apply."
        ),
        "excerpt": _document_excerpt(f),
        "preview_url": "/api/proposals/relationship_pending:evolution/preview",
        "severity": "medium",
        "created_at": mtime,
        "approve_url": "/api/relationship/pending/approve",
        "reject_url":  "/api/relationship/pending/reject",
        "deep_link":   "/control/relationship",
        "payload": {
            "filename": f.name,
            "preview_path": "memory/pending/relationship-evolution.md",
        },
    }]


def _clip(text: str, limit: int) -> str:
    """Truncate visibly. A cut string that looks whole is a lie (Rule 20)."""
    text = text or ""
    if len(text) <= limit:
        return text
    return text[: max(0, limit - 1)].rstrip() + "…"


def _strip_frontmatter(raw: str) -> str:
    """Body of a vault document, without its YAML block.

    Split on the LEADING fence only. A document whose body contains a ``---``
    horizontal rule would otherwise lose everything above it.

    A DISPLAY strip, deliberately not a parse: it cannot raise, so a document
    with malformed YAML still previews instead of 500ing at the moment the
    user most needs to read it. Measured against the real parser over 41 live
    documents (40 reflections + the relationship pending file): byte-identical
    on every one. The pending relationship file carries a SECOND ``---`` block
    — the proposed RELATIONSHIP.md's own frontmatter — and both this and
    ``frontmatter.loads`` keep it, which is right: it is content that will be
    written, and /memory's reviewer shows it too.
    """
    if not raw.lstrip().startswith("---"):
        return raw
    parts = raw.split("---", 2)
    return parts[2] if len(parts) == 3 else raw


def _document_excerpt(path: Path, limit: int = 400) -> str:
    """First real prose of a document, for a card that asks about it.

    A proposal that says "approve this" while showing nothing OF it is the
    dead end Rule 29 forbids: the owner's inbox held five reflection cards
    carrying ONE distinct title and ONE distinct summary between them, and
    asked — correctly — "how can I approve without seeing them".

    Headings are dropped rather than rendered, because every reflection opens
    with the same ``## Summary`` and a card whose first line is identical
    across five rows distinguishes nothing. The excerpt is a TASTE; the full
    text is one click away via ``preview_url``.
    """
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
    # EVERY leading fenced block, not just the first. The pending
    # relationship file wraps a document that carries its own frontmatter,
    # so one strip left the card opening `--- type: relationship updated:
    # 2026-09-20 —` : three lines of the budget spent on metadata that
    # distinguishes nothing, which is the defect wearing a longer costume.
    # The full preview deliberately keeps that inner block — it is content
    # that will be written — so the two strips are not the same job.
    body = raw
    while True:
        stripped = _strip_frontmatter(body)
        if stripped == body:
            break
        body = stripped
    lines = [
        ln.strip()
        for ln in body.splitlines()
        if ln.strip() and not ln.lstrip().startswith("#")
    ]
    return _clip(" ".join(lines), limit)


def _pending_date(stem: str) -> str:
    """Extract the ``YYYY-MM-DD`` a pending-memory filename ends with.

    Both conventions in the wild end the same way (``memory_2026-07-28`` and
    ``memory-updates_2026-07-28``), so splitting on the LAST underscore is
    stable across them. Falls back to the whole stem rather than an empty
    segment, which would silently produce a different route.
    """
    tail = stem.rsplit("_", 1)[-1].strip()
    return tail or stem


def _load_memory_pending(
    vault_dir: Path, cap: int | None = None
) -> list[dict[str, Any]]:
    """Pending memory consolidations awaiting approval. Read directly
    so this stays cheap (no DB hit).

    Matches BOTH naming conventions. The glob was ``memory_*.md`` while the
    consolidator writes ``memory-updates_<date>.md``, so it matched nothing
    and the kind never reached the inbox; the older name is kept so a vault
    carrying it does not lose its cards.

    Only genuinely-pending files surface. A live vault held 57 of these of
    which 55 were approved and 2 rejected — fixing the glob alone would have
    re-offered 57 already-decided consolidations for approval.
    """
    from agntspace.vault.paths import VaultPaths

    pending = VaultPaths(vault_dir).resolve("memory/pending")
    if not pending.is_dir():
        return []
    candidates = [
        f
        for pattern in ("memory-updates_*.md", "memory_*.md")
        for f in pending.glob(pattern)
        if _is_pending(f)
    ]
    shown, total = _capped(candidates, cap)
    note = _cap_note(len(shown), total, "/memory")

    out: list[dict[str, Any]] = []
    for f in shown:
        try:
            mtime = datetime.fromtimestamp(f.stat().st_mtime, UTC).isoformat()
        except Exception:
            mtime = ""
        out.append({
            "id": f"memory_pending:{f.stem}",
            "kind": "memory_pending",
            # See `_KIND_TOTAL_FIELD` — without this the aggregator counts the
            # slice and the inbox reports the cap as the pending count.
            "kind_total": total,
            "title": f"Memory consolidation: {_pending_date(f.stem)}",
            "summary": (
                "Daily memory consolidation drafted from journal + chat. "
                "Approve to apply, reject to discard." + note
            ),
            "excerpt": _document_excerpt(f),
            "preview_url": f"/api/proposals/memory_pending:{f.stem}/preview",
            "severity": "low",
            "created_at": mtime,
            # The date segment is REQUIRED — the routes are
            # `/pending/{date}/approve|reject`. Without it the request 405s,
            # and even if it landed the server could not know which day's
            # consolidation the card meant. Derived from the trailing
            # `_<date>` so it survives either filename convention.
            "approve_url": f"/api/memory/pending/{_pending_date(f.stem)}/approve",
            "reject_url":  f"/api/memory/pending/{_pending_date(f.stem)}/reject",
            "deep_link":   _app_link("/memory", date=_pending_date(f.stem)),
            "payload": {
                "filename": f.name,
                "preview_path": f"memory/pending/{f.name}",
                "pending_total": total,
            },
        })
    return out


# Kinds whose approve step encodes a CHOICE the detector had to GUESS, and a
# route that takes the same action the other way. Nothing else about the card
# changes: a kind absent from this map ships an empty `alternate_url` and the
# UI renders the usual two buttons.
#
# Why it exists: entity-identity picks which of two near-identical names
# survives a merge by authority then triple count — a ranking that cannot know
# which SPELLING is correct. A user who agreed the pair was one entity but not
# with the surviving name had exactly one button available, "Not the same",
# which discards a true finding and cools the pair down for 30 days.
#
# The verb + effect text lives in `kinds.yaml` beside approve/reject; only the
# wiring is here. Both halves are required — the coverage guard fails a kind
# that declares one without the other.
_ALTERNATE_PATHS: dict[str, str] = {  # arch:deterministic — route wiring, not strategy: one fixed route per kind
    "entity-identity": "/api/graph/identity-proposals/{id}/approve-swapped",
    "shared-slug": "/api/shared-slugs/proposals/{id}/keep-separate",
    # The detector guesses that a repeated failure is a mistake; a merge gate fails by design.
    "lesson-gap": "/api/lesson-gaps/proposals/{id}/expected",
}


# Kinds whose SUBJECT is a document the user is being asked to approve, and
# the loader that knows where that document lives. `GET /{id}/preview` reads
# this to answer "show me the thing before I decide" (Rule 29 — an outcome
# the user can act on must be one they can SEE).
#
# The preview route re-runs the loader UNCAPPED and matches the row by id
# rather than parsing a path out of the id. That is deliberate: it means the
# route can only ever open a file the inbox itself would have offered, so a
# crafted id cannot reach a document the loader's own `_is_pending` filter
# would have excluded — let alone one outside the vault.
#
# Every loader here is called with the vault dir alone, i.e. uncapped — the
# cap exists to keep the INBOX short, and it must never decide whether a card
# already on screen can be opened.
_PREVIEW_LOADERS: dict[str, Any] = {
    "reflection_pending": _load_reflection_pending,
    "memory_pending": _load_memory_pending,
    "relationship_pending": _load_relationship_pending,
    "skill_revision": _load_skill_revisions,
    "lesson_gap": _load_lesson_gap,
}


def _distinct_from_summary(description: str | None, rationale: str | None) -> bool:
    """True when the cause block would say something the summary does not.

    Reuses the write-layer comparison so the two cannot drift into disagreeing
    about what "the same text" means — one definition, applied on write and
    again on read for rows written before the write-layer gate existed.
    """
    from agntspace.automation.capability_proposals import _normalized

    return bool(_normalized(description)) and _normalized(description) != _normalized(
        rationale
    )


def _load_capability_proposals(vault_dir: Path, kind: str) -> list[dict[str, Any]]:
    """Generic loader for capability-gap proposals (Rule 21 closure).

    Reads from ``capability_proposals.list_pending(vault_dir, kind)`` and
    maps each entry into the unified-inbox shape. The three sibling
    detectors (missing-tool / missing-agent / missing-contract-action)
    all share this loader — only the ``kind`` discriminator changes.
    """
    try:
        from agntspace.automation.capability_proposals import list_pending
    except Exception:
        return []
    try:
        items = list_pending(vault_dir, kind)
    except Exception:
        log.debug("capability proposals (%s) load failed", kind, exc_info=True)
        return []

    inbox_kind, deep_link, approve_path, reject_path = {
        "tool": (
            "missing_tool",
            "/proposals?kind=missing_tool",
            "/api/tools/proposals/{id}/approve",
            "/api/tools/proposals/{id}/reject",
        ),
        "agent": (
            "missing_agent",
            "/proposals?kind=missing_agent",
            "/api/agents/proposals/{id}/approve",
            "/api/agents/proposals/{id}/reject",
        ),
        "contract-action": (
            "missing_contract_action",
            "/proposals?kind=missing_contract_action",
            "/api/contract-actions/proposals/{id}/approve",
            "/api/contract-actions/proposals/{id}/reject",
        ),
        # 2026-07-20 (chip task_38b41814) — template actions absent from
        # the live CONTRACT.md (default-deny = the feature never arrived)
        "contract-drift": (
            "contract_drift",
            "/proposals?kind=contract_drift",
            "/api/contract-drift/proposals/{id}/approve",
            "/api/contract-drift/proposals/{id}/reject",
        ),
        # 2026-07-20 — orphan ledger category slugs (usage without a
        # taxonomy entry); approve adopts via category_service.adopt_orphan
        # 2026-08-04 — investor positions the book cannot value truthfully.
        # Approve REFRESHES from a connected provider and only clears the card
        # when an observation actually lands; nothing answered leaves it open.
        # 2026-08-04 — events a company did to a holding, which the ledger has
        # no way to learn about. Approve WRITES a transaction (a split also
        # replays every tax lot), so these are the only proposal verbs that
        # mutate the financial record.
        "corporate-action": (
            "corporate_action",
            "/proposals?kind=corporate_action",
            "/api/corporate-actions/proposals/{id}/approve",
            "/api/corporate-actions/proposals/{id}/reject",
        ),
        "dividend-event": (
            "dividend_event",
            "/proposals?kind=dividend_event",
            "/api/dividend-events/proposals/{id}/approve",
            "/api/dividend-events/proposals/{id}/reject",
        ),
        "falsifier-breach": (
            "falsifier_breach",
            "/proposals?kind=falsifier_breach",
            "/api/falsifier-breaches/proposals/{id}/approve",
            "/api/falsifier-breaches/proposals/{id}/reject",
        ),
        "market-data-gap": (
            "market_data_gap",
            "/proposals?kind=market_data_gap",
            "/api/market-data-gaps/proposals/{id}/approve",
            "/api/market-data-gaps/proposals/{id}/reject",
        ),
        "category-orphan": (
            "category_orphan",
            "/proposals?kind=category_orphan",
            "/api/category-orphans/proposals/{id}/approve",
            "/api/category-orphans/proposals/{id}/reject",
        ),
        # 2026-11-21 — the same edit in several of the agent's email drafts.
        "video-style-study": (
            "video_style_study",
            "/proposals?kind=video_style_study",
            "/api/video-style-studies/proposals/{id}/approve",
            "/api/video-style-studies/proposals/{id}/reject",
        ),
        "video-style-rule": (
            "video_style_rule",
            "/proposals?kind=video_style_rule",
            "/api/video-style-rules/proposals/{id}/approve",
            "/api/video-style-rules/proposals/{id}/reject",
        ),
        "email-style-rule": (
            "email_style_rule",
            "/proposals?kind=email_style_rule",
            "/api/email-style-rules/proposals/{id}/approve",
            "/api/email-style-rules/proposals/{id}/reject",
        ),
        # 2026-09-01 — retro duplicate audit's ONE summary card; the real
        # actions (resolve/suppress per group) live on /finance/duplicates.
        "finance-duplicate": (
            "finance_duplicate",
            "/finance/duplicates",
            "/api/finance-duplicates/proposals/{id}/approve",
            "/api/finance-duplicates/proposals/{id}/reject",
        ),
        # 2026-08-27 (people v2) — a well-evidenced person with no contact
        # card. Approve is a REAL constructive write: PeopleService creates
        # the card (name + entity link) in the contacts collection.
        "contact-candidate": (
            "contact_candidate",
            "/proposals?kind=contact_candidate",
            "/api/contact-candidates/proposals/{id}/approve",
            "/api/contact-candidates/proposals/{id}/reject",
        ),
        # 2026-08-06 — a description the classifier cannot place. Approve is a
        # REAL mutation (records it in the vault's dont_autoclassify), and it
        # is self-resolving: needs_classification then returns False, so the
        # sweep stops re-queueing and this kind cannot re-propose.
        "uncategorized-line": (
            "uncategorized_line",
            "/proposals?kind=uncategorized_line",
            "/api/uncategorized-lines/proposals/{id}/approve",
            "/api/uncategorized-lines/proposals/{id}/reject",
        ),
        # 2026-07-29 — the same subject compiled into several wiki pages under
        # different taxonomy buckets. Approve is an ACKNOWLEDGEMENT, not a
        # merge: choosing which title survives and repointing inbound links are
        # decisions the detector has no basis to make.
        "duplicate-article": (
            "duplicate_article",
            "/proposals?kind=duplicate_article",
            "/api/duplicate-articles/proposals/{id}/approve",
            "/api/duplicate-articles/proposals/{id}/reject",
        ),
        # 2026-11-23 — two subject articles in one base under one slug.
        # Approve folds the page into the slug's article (its file is moved
        # to the base's archive); the third button keeps both and gives the
        # page a slug of its own.
        "shared-slug": (
            "shared_slug",
            "/proposals?kind=shared_slug",
            "/api/shared-slugs/proposals/{id}/approve",
            "/api/shared-slugs/proposals/{id}/reject",
        ),
        # 2026-11-24: a base's library holds the same file more than once.
        # One card per base; approve keeps one copy of each and moves the
        # spare ones to the base's archive folder.
        "library-duplicates": (
            "library_duplicates",
            "/proposals?kind=library_duplicates",
            "/api/library-duplicates/proposals/{id}/approve",
            "/api/library-duplicates/proposals/{id}/reject",
        ),
        # 2026-07-29 — wiki pages whose TITLE is a description rather than a
        # name ("Implied role from the image"), so no source can ever fill
        # them and they are re-offered to the compile pass forever. Approve is
        # an ACKNOWLEDGEMENT: delete_article is a hard unlink with no archive,
        # so a one-click destructive approve is not on offer.
        "pseudo-entity-stub": (
            "pseudo_entity_stub",
            "/proposals?kind=pseudo_entity_stub",
            "/api/pseudo-entity-stubs/proposals/{id}/approve",
            "/api/pseudo-entity-stubs/proposals/{id}/reject",
        ),
        # 2026-07-25 — Rule 21 slice 2: predicates the extractor keeps
        # producing that the ontology cannot express (each one stored as the
        # generic related_to). Approve defines it via the shared mutation.
        "ontology-predicate": (
            "ontology_predicate",
            "/proposals?kind=ontology_predicate",
            "/api/ontology-predicates/proposals/{id}/approve",
            "/api/ontology-predicates/proposals/{id}/reject",
        ),
        # Calendar v2 (2026-07-27) — date-bound requests stranded in the
        # dateless open-loop store. Approve creates the real (often recurring)
        # calendar entry and resolves the loop.
        "calendar-promotion": (
            "calendar_promotion",
            "/proposals?kind=calendar_promotion",
            "/api/calendar-promotions/proposals/{id}/approve",
            "/api/calendar-promotions/proposals/{id}/reject",
        ),
        # Calendar v2 P5 (2026-07-27) - two entries that overlap in time.
        # Approve moves the movable one to a real free slot (or, when none was
        # found, just acknowledges the clash); reject keeps both as they are.
        "calendar-overbooking": (
            "calendar_overbooking",
            "/proposals?kind=calendar_overbooking",
            "/api/calendar-overbookings/proposals/{id}/approve",
            "/api/calendar-overbookings/proposals/{id}/reject",
        ),
        # Rule 26 (2026-07-27) — a failure surface offered the user a remedy
        # that only development can deliver, and it kept recurring. Approve
        # acknowledges it as real work (no auto-fix exists, by definition).
        "remediation-gap": (
            "remediation_gap",
            "/proposals?kind=remediation_gap",
            "/api/remediation-gaps/proposals/{id}/approve",
            "/api/remediation-gaps/proposals/{id}/reject",
        ),
        "skill-completeness": (
            "skill_completeness",
            "/proposals?kind=skill_completeness",
            "/api/skill-completeness/proposals/{id}/approve",
            "/api/skill-completeness/proposals/{id}/reject",
        ),
        "stale-skill": (
            "stale_skill",
            "/proposals?kind=stale_skill",
            "/api/stale-skills/proposals/{id}/approve",
            "/api/stale-skills/proposals/{id}/reject",
        ),
        # P5.2 Phase 1 (2026-05-20 night) — agent behavior anomalies
        "agent-anomaly": (
            "agent_anomaly",
            "/proposals?kind=agent_anomaly",
            "/api/agent-anomaly/proposals/{id}/approve",
            "/api/agent-anomaly/proposals/{id}/reject",
        ),
        # 2026-06-11 — split-brain entity merge proposals (fold-equal name
        # variants + LLM-verified first-name containment). Approval routes
        # through the reversible merge path; rejection cooldowns the pair.
        "entity-identity": (
            "entity_identity",
            "/proposals?kind=entity_identity",
            "/api/graph/identity-proposals/{id}/approve",
            "/api/graph/identity-proposals/{id}/reject",
        ),
        # 2026-07-07 — audit Phase 1b. Entities frozen as `person` by the
        # pre-2026-05-01 compile default that the LLM judges implausible (dam
        # failures, sailboats, common nouns, citations). Approval routes through
        # the reversible retype surface; rejection cooldowns the entity.
        "entity-retype": (
            "entity_retype",
            "/proposals?kind=entity_retype",
            "/api/graph/retype-proposals/{id}/approve",
            "/api/graph/retype-proposals/{id}/reject",
        ),
        # 2026-06-16 — auto-learned per-merchant extraction hints. Detected
        # by the hint-learning analyzer when the user keeps correcting the
        # same merchant the same way. Approval writes merchant.extraction_hints
        # (the existing re-extract path then uses it); rejection cooldowns the
        # (merchant, pattern) so it isn't re-proposed.
        "merchant-hint": (
            "merchant_hint",
            "/proposals?kind=merchant_hint",
            "/api/finance/hint-proposals/{id}/approve",
            "/api/finance/hint-proposals/{id}/reject",
        ),
        # 2026-06-28 — auto-learned buyer-vs-seller exemplars. Detected when
        # the user keeps correcting the merchant away from the same misread
        # name. Approval appends the lesson to the injectable approved store
        # (the re-extract path reads it); rejection cooldowns the pattern.
        "receipt-exemplar": (
            "receipt_exemplar",
            "/proposals?kind=receipt_exemplar",
            "/api/finance/exemplar-proposals/{id}/approve",
            "/api/finance/exemplar-proposals/{id}/reject",
        ),
        # 2026-07-02 — model-catalog freshness. Detected when the
        # catalog.refreshed stamp in model-routing/models.yaml exceeds the
        # threshold. Approval is acknowledgment (the refresh itself is a
        # research task); rejection re-proposes at next cadence while stale.
        "model-catalog": (
            "model_catalog",
            "/proposals?kind=model_catalog",
            "/api/model-catalog/proposals/{id}/approve",
            "/api/model-catalog/proposals/{id}/reject",
        ),
        # 2026-09-11 — a local model the registry offers that the capability
        # table has never heard of. The catalog kind above watches a calendar
        # stamp and the ollama-update kind watches models already pulled;
        # neither can see a new family shipping. Approve = acknowledge: adopting
        # a model means a MEASURED capability entry plus a pull.
        "model-market": (
            "model_market",
            "/proposals?kind=model_market",
            "/api/model-market/proposals/{id}/approve",
            "/api/model-market/proposals/{id}/reject",
        ),
        # 2026-10-02 — cloud models a provider lists that the catalog does not
        # name, one card per provider. Approve = acknowledge; both verbs are
        # remembered per model id so a decided release never returns.
        "model-release": (
            "model_release",
            "/proposals?kind=model_release",
            "/api/model-release/proposals/{id}/approve",
            "/api/model-release/proposals/{id}/reject",
        ),
        # 2026-09-02 (bots A2) — an integration the agent needed and could
        # not use. Approve = acknowledge; connecting is the user's move in
        # Settings (their credentials, Rule 7).
        "integration-gap": (
            "integration_gap",
            "/proposals?kind=integration_gap",
            "/api/integration-gaps/proposals/{id}/approve",
            "/api/integration-gaps/proposals/{id}/reject",
        ),
        # 2026-11-19 — the CI lesson loop (agent_runs): a failure that came
        # back with no lesson, and a lesson class recorded again after its
        # guard shipped. Approve = acknowledge; the lesson and the guard are
        # work in the repository.
        "lesson-gap": (
            "lesson_gap",
            "/agent-runs",
            "/api/lesson-gaps/proposals/{id}/approve",
            "/api/lesson-gaps/proposals/{id}/reject",
        ),
        "guard-not-held": (
            "guard_not_held",
            "/agent-runs",
            "/api/guards-not-held/proposals/{id}/approve",
            "/api/guards-not-held/proposals/{id}/reject",
        ),
        "routine-suggestion": (
            "routine_suggestion",
            "/routines",
            "/api/routine-suggestions/proposals/{id}/approve",
            "/api/routine-suggestions/proposals/{id}/reject",
        ),
        "unused-app": (
            "unused_app",
            "/connections",
            "/api/unused-apps/proposals/{id}/approve",
            "/api/unused-apps/proposals/{id}/reject",
        ),
        # 2026-09-03 (bots B2) — a signed-in site in the agent browser whose
        # session is old or expired. Approve = sign out NOW (the user's click
        # is the act — Rule 30); nothing expires on its own.
        "site-session-stale": (
            "site_session_stale",
            "/proposals?kind=site_session_stale",
            "/api/site-session-stale/proposals/{id}/approve",
            "/api/site-session-stale/proposals/{id}/reject",
        ),
        # 2026-09-07 (bots B6) — a routine that could not run because this
        # computer was asleep or off past the catch-up window. Approve =
        # acknowledge (nothing can un-miss a run); the remedies are the
        # user's: keep the machine awake, move the schedule, a second node.
        "routine-blocked-offline": (
            "routine_blocked_offline",
            "/proposals?kind=routine_blocked_offline",
            "/api/routine-blocked-offline/proposals/{id}/approve",
            "/api/routine-blocked-offline/proposals/{id}/reject",
        ),
        # 2026-08-12 — model health. Detected when failure evidence for a
        # model the CURRENT routing resolves to crosses the thresholds.
        # Approval is acknowledgment (the routing change is the user's move
        # — /llm panel or a per-agent pin); rejection re-proposes at next
        # cadence while the model keeps failing.
        "model-health": (
            "model_health",
            "/proposals?kind=model_health",
            "/api/model-health/proposals/{id}/approve",
            "/api/model-health/proposals/{id}/reject",
        ),
        # 2026-08-12 — local model update. Detected by comparing installed
        # manifest digests against the Ollama registry. Approval is
        # acknowledgment (the pull stays manual — long download); a
        # completed pull changes the digest and retires the finding.
        "ollama-model-update": (
            "ollama_model_update",
            "/proposals?kind=ollama_model_update",
            "/api/ollama-model-update/proposals/{id}/approve",
            "/api/ollama-model-update/proposals/{id}/reject",
        ),
        # 2026-07-15 / 2026-11-08 — feature liveness. Missing a declared
        # production cadence is a persistent operational error. Acknowledge
        # records that the owner reviewed it but deliberately keeps the card
        # open; only measured recovery or an explicitly disabled expectation
        # closes it. Do not offer Dismiss: hiding an active incident would be
        # indistinguishable from recovery.
        "feature-liveness": (
            "feature_liveness",
            "/proposals?kind=feature_liveness",
            "/api/feature-liveness/proposals/{id}/approve",
            "",
        ),
    }.get(
        kind,
        ("unknown", "/proposals", "", ""),
    )

    out: list[dict[str, Any]] = []
    for p in items:
        # Severity heuristic: how many call sites reference the missing
        # thing. The detectors stamp this in payload — fall back to 1.
        ref_count = 0
        if kind == "tool":
            ref_count = int(p.payload.get("granting_skill_count", 0) or 0)
        elif kind == "contract-action":
            ref_count = int(p.payload.get("using_count", 0) or 0)
        # agent kind has no count — orphans are 0/1 by definition.

        severity = "high" if ref_count >= 5 else (
            "medium" if ref_count >= 2 else "low"
        )
        # Agent orphans default to medium (silent runtime breakage).
        if kind == "agent":
            severity = "medium"
        # Skill-completeness severity tracks gap_count: 2 missing
        # surfaces (no triggers AND no tools_granted) is the worst-case
        # archer-presentation shape and ships as medium so the user
        # sees it prominently in the unified inbox.
        if kind == "skill-completeness":
            gap_count = int(p.payload.get("gap_count", 0) or 0)
            severity = "medium" if gap_count >= 2 else "low"
        # Contract drift: a blocked-tier template action absent = a
        # feature hard-dead under default-deny → high; confirm/allow
        # tiers surface as medium (the feature exists but is refused
        # wherever checked).
        if kind == "contract-drift":
            tier = str(p.payload.get("template_tier") or "confirm")
            severity = "high" if tier == "block" else "medium"
        # Stale-skill severity tracks days_idle. 90-180 days = low
        # (housekeeping); 180-365 = medium; 365+ = high. Even at high
        # the user choice is reversible (archive is just a move) so we
        # don't surface anything as critical.
        if kind == "stale-skill":
            days_idle = int(p.payload.get("days_idle", 0) or 0)
            severity = "high" if days_idle >= 365 else (
                "medium" if days_idle >= 180 else "low"
            )
        # Entity-identity pairs are medium across the board: every one is
        # a real epistemic split (facts scattered over two nodes), and the
        # approval is reversible via the merge-audit panel — never critical.
        if kind == "entity-identity":
            severity = "medium"
        # Merchant-hint proposals track evidence_count: 3+ corrections of
        # the same shape is a confident pattern (medium); 2 is the floor
        # (low). Approval is reversible (the user can clear the hint in
        # merchant settings), so never critical.
        if kind == "merchant-hint":
            ev = int(p.payload.get("evidence_count", 0) or 0)
            severity = "medium" if ev >= 3 else "low"
        # Receipt-exemplar proposals track evidence_count too: 3+ identity
        # corrections is a confident buyer-vs-seller pattern (medium); 2 is
        # the floor (low). Approval is reversible (prune on the Learning tab).
        if kind == "receipt-exemplar":
            ev = int(p.payload.get("evidence_count", 0) or 0)
            severity = "medium" if ev >= 3 else "low"
        # Model-catalog staleness severity tracks how far past the
        # threshold the stamp is: >2× threshold (or no stamp at all) =
        # medium; otherwise low (housekeeping). Never critical — a stale
        # catalog degrades freshness, it doesn't break anything.
        if kind == "model-catalog":
            age = p.payload.get("age_days")
            threshold = int(p.payload.get("max_age_days", 45) or 45)
            severity = (
                "medium"
                if age is None or int(age or 0) >= 2 * threshold
                else "low"
            )
        # Model-health severity tracks how many independent signals fired:
        # one threshold = medium (real evidence, user should look); two or
        # more (errors AND junk AND/OR zero-effect) = high — the model is
        # failing the user's work from several directions at once.
        if kind == "model-health":
            signal_count = len(p.payload.get("signals") or [])
            severity = "high" if signal_count >= 2 else "medium"
        # Ollama updates are housekeeping — the installed copy keeps
        # working, it's just behind upstream. Never above low.
        if kind == "ollama-model-update":
            severity = "low"
        # A cloud release the catalog misses is something the owner asked to
        # be told about (2026-10-02) — above housekeeping, never urgent.
        # A guard that did not hold is a broken safety net; a missing lesson
        # is a repeat with nothing learned. Both above housekeeping.
        if kind in ("lesson-gap", "guard-not-held"):
            severity = "medium"
        if kind == "model-release":
            severity = "medium"
        # Feature-liveness severity: a subsystem that has produced NOTHING,
        # EVER is a different animal from one that went quiet recently. The
        # former is the 2026-07-09 audit's whole finding — machinery shipped,
        # written up, and never once run in production.
        if kind == "feature-liveness":
            never_produced = str(p.payload.get("last_seen", "")) in ("", "never")
            severity = "high" if never_produced else "medium"

        approve_url = approve_path.replace("{id}", p.proposal_id) if approve_path else ""
        reject_url = reject_path.replace("{id}", p.proposal_id) if reject_path else ""
        alternate_path = _ALTERNATE_PATHS.get(kind, "")
        alternate_url = (
            alternate_path.replace("{id}", p.proposal_id) if alternate_path else ""
        )

        out.append({
            "id": f"{inbox_kind}:{p.proposal_id}",
            "kind": inbox_kind,
            "title": p.title or f"{kind} proposal: {p.target}",
            "summary": (p.description or p.rationale or "")[:600],
            # The detector writes a rationale explaining WHY it fired — what it
            # measured, what it compared against, what the user should weigh.
            # `summary` above can only ever show one of the two, and
            # `description` always wins, so every detector's reasoning was
            # being computed and then dropped on the floor. Carry it
            # separately as the card's cause (Rule 26). Truncation is MARKED,
            # never silent — a rationale that stops mid-sentence and looks
            # complete is the same class of lie as a capped count (Rule 20).
            # Longest observed in a live vault is ~850, so the cap is a
            # backstop rather than a routine trim.
            #
            # The condition is "is there a description DISTINCT from this",
            # not "is there a description". The weaker test was satisfied by
            # `description=rationale, rationale=rationale`, so the card
            # rendered the identical paragraph twice, one directly above the
            # other. `write_proposal` now blanks such a description, but rows
            # written before that stay on disk until approved — this keeps
            # them rendering once. Compared on the RAW fields, never the
            # clipped ones: at >600 chars the summary is a PREFIX of the
            # cause, so comparing the rendered strings would miss the very
            # duplicates that are long enough to matter.
            "cause": (
                _clip(p.rationale or "", 1200)
                if _distinct_from_summary(p.description, p.rationale)
                else ""
            ),
            "severity": severity,
            **(
                {"operational_status": "error", "persistent": True}
                if kind == "feature-liveness"
                else {}
            ),
            "created_at": _safe_iso(p.created_at),
            "approve_url": approve_url,
            "reject_url": reject_url,
            # Empty for every kind without a third route — the card and the
            # CLI both treat "" as "this kind has no alternate action".
            "alternate_url": alternate_url,
            "deep_link": deep_link,
            "payload": p.to_dict(),
        })
    return out


def _load_dispatch_failures(dispatch_state) -> list[dict[str, Any]]:  # type: ignore[no-untyped-def]
    """Phase 6 (2026-04-30) — Rule 21 closure for dispatch state machine.

    Surfaces dormant per-KB dispatch states as user-actionable proposals.
    A KB lands here when 3 consecutive zero-effects in active → escalating
    → 3 more zero-effects → dormant. The user must explicitly approve retry
    (resets state, gives the next dispatch a fresh chance) OR dismiss
    (sets a cooldown so the dormant row stops surfacing for N days).

    Escalating rows are NOT surfaced — they're the system's "trying harder"
    interim state, not yet user-actionable. Cooldown-active dormant rows
    are filtered out so dismissed proposals don't immediately re-appear.

    Defensive: ``dispatch_state`` service may be None (older deploy /
    minimal install). Returns [] without raising.
    """
    if dispatch_state is None:
        return []
    try:
        # Accessing the in-memory _fallback_rows OR running list_non_active_states
        # — both are async, but we're in a sync loader. Use the runtime asyncio
        # adapter. The aggregator's parent is async; we wrap in a coroutine
        # marker the caller will recognize. Simpler: read from the service's
        # ``_fallback_rows`` for synchronous access OR call sync method. The
        # service IS async, so we have to await — meaning this loader has to be
        # async too OR the aggregator must support async loaders.
        #
        # Pattern: the existing _load_capability_proposals etc. are sync and
        # read from filesystem. dispatch_state lives in SQLite. Use a
        # `run_until_complete`-style sync bridge OR refactor the aggregator
        # to support async. The cleanest answer is async loaders — but that's
        # an aggregator-wide change. Defer: read directly from the SQLite
        # connection that backs the service, sync.
        # The service uses aiosqlite over an in-memory or file-backed DB.
        # For Phase 6, we route through a public helper that returns a
        # snapshot without awaiting — added below.
        snapshot = getattr(dispatch_state, "snapshot_non_active", None)
        if not callable(snapshot):
            return []
        rows = snapshot() or []
    except Exception:
        log.debug("dispatch_failures loader failed", exc_info=True)
        return []

    out: list[dict[str, Any]] = []
    for row in rows:
        # Only surface DORMANT (give-up) rows. Escalating is the system
        # trying harder — not yet user-actionable.
        state = row.get("state") if isinstance(row, dict) else getattr(row, "state", "")
        if state != "dormant":
            continue

        # Skip rows under active cooldown (user dismissed).
        cooldown_active = (
            row.get("cooldown_active") if isinstance(row, dict)
            else (callable(getattr(row, "cooldown_active", None))
                  and row.cooldown_active())
        )
        if cooldown_active:
            continue

        slug = row.get("slug") if isinstance(row, dict) else getattr(row, "slug", "")
        scope = row.get("scope") if isinstance(row, dict) else getattr(row, "scope", "watcher_ingest")
        last_error = (
            row.get("last_error_preview") if isinstance(row, dict)
            else getattr(row, "last_error_preview", "")
        )
        last_change = (
            row.get("last_state_change_iso") if isinstance(row, dict)
            else getattr(row, "last_state_change_iso", "")
        )
        consecutive = int(
            row.get("consecutive_escalation_failures") if isinstance(row, dict)
            else getattr(row, "consecutive_escalation_failures", 0)
        )

        approve_url = f"/api/pipeline/dispatch-state/{slug}/reset?scope={scope}"
        reject_url = f"/api/pipeline/dispatch-state/{slug}/cooldown"

        out.append({
            "id": f"dispatch_failure:{slug}:{scope}",
            "kind": "dispatch_failure",
            "title": f"KB '{slug}' is stuck (dormant)",
            "summary": (
                f"After {consecutive} consecutive escalation failures, dispatch is paused for this KB. "
                f"Last error: {last_error or '(none captured)'}. "
                f"Approve retry to reset and try again, or dismiss to silence for {7} days."
            ),
            "severity": "high",  # dormant means the user MUST act
            "created_at": last_change or "",
            "approve_url": approve_url,
            "reject_url": reject_url,
            "deep_link": "/pipeline",
            "payload": {
                "slug": slug,
                "scope": scope,
                "state": state,
                "consecutive_escalation_failures": consecutive,
                "last_error_preview": last_error,
                "last_state_change_iso": last_change,
            },
        })
    return out


def _load_research_update_proposals(proposal_store) -> list[dict[str, Any]]:  # type: ignore[no-untyped-def]
    """S3.B — research_update proposals from research-deep synthesis.

    Each pending proposal is a "Recommended Vault Update" bullet from a
    research_topic_deep synthesis page. The user one-clicks approve /
    reject / dismiss; trust feedback flows to the researcher agent (S4).

    Defensive: returns [] when the store isn't wired (older deploy or
    minimal install).
    """
    if proposal_store is None:
        return []
    try:
        snapshot = getattr(proposal_store, "list_pending", None)
        if not callable(snapshot):
            return []
        proposals = snapshot() or []
    except Exception:
        log.debug("research_update loader failed", exc_info=True)
        return []

    from datetime import UTC as _UTC
    from datetime import datetime as _dt

    out: list[dict[str, Any]] = []
    for prop in proposals:
        if hasattr(prop, "to_dict"):
            data = prop.to_dict()
        else:
            data = dict(prop)
        proposal_id = data.get("proposal_id", "")
        topic = data.get("topic", "")
        recommendation = data.get("recommendation", "")
        severity = data.get("severity", "medium")
        created_ts = data.get("created_at") or 0
        try:
            created_iso = _dt.fromtimestamp(float(created_ts), tz=_UTC).isoformat()
        except Exception:
            created_iso = ""
        # Truncate the recommendation in the title — long bullets break
        # the card layout. Full text stays in the payload so the UI can
        # render it on hover / expand.
        truncated = recommendation if len(recommendation) <= 80 else recommendation[:77] + "..."

        out.append({
            "id": f"research_update:{proposal_id}",
            "kind": "research_update",
            "title": f"Update suggested for '{topic}'",
            "summary": truncated,
            "severity": severity,
            "created_at": created_iso,
            "approve_url": f"/api/research/proposal/{proposal_id}/approve",
            "reject_url": f"/api/research/proposal/{proposal_id}/reject",
            # research_update is the first kind with a 3-state state
            # machine (approve / reject / dismiss).  Dismiss = "seen,
            # no signal" — distinct from reject (which carries a
            # needs_improvement Bayesian signal).  Without this, users
            # have to lie to the trust posterior to acknowledge an
            # irrelevant recommendation.
            "dismiss_url": f"/api/research/proposal/{proposal_id}/dismiss",
            "deep_link": data.get("source_synthesis_path", "") or "/proposals",
            "payload": {
                "proposal_id": proposal_id,
                "topic": topic,
                "target_kb": data.get("target_kb", ""),
                "recommendation": recommendation,
                "source_synthesis_path": data.get("source_synthesis_path", ""),
                "correlation_id": data.get("correlation_id", ""),
            },
        })
    return out


def _load_email_mention_proposals(vault_dir: Path) -> list[dict[str, Any]]:
    """Phase 3 second-brain — pending email-mention review proposals.

    Each pending file at ``<vault>/agntspace/memory/pending/email-mentions/<id>.json``
    is one email body whose Title-Case scan surfaced known entities.
    User reviews subject + sender + per-mention snippet; approve emits
    ``references`` triples, reject discards. Privacy-sensitive: email
    content NEVER auto-flows into the graph without explicit approval.
    """
    out: list[dict[str, Any]] = []
    pending_dir = vault_dir / "agntspace" / "memory" / "pending" / "email-mentions"
    if not pending_dir.is_dir():
        return out
    try:
        files = sorted(
            pending_dir.glob("*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    except Exception:
        return out
    import json as _json
    for f in files:
        try:
            data = _json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        pid = data.get("id") or ""
        if not pid:
            continue
        mentions = data.get("mentions") or []
        count = len(mentions) if isinstance(mentions, list) else 0
        subject = data.get("subject") or "(no subject)"
        sender = data.get("sender") or "(unknown sender)"
        # Severity follows mention count: 5+ entities is high (lots of
        # data flowing into the graph), 2+ medium, 1 low.
        severity = "high" if count >= 5 else ("medium" if count >= 2 else "low")
        title = (
            f"Email mentions: \"{subject[:80]}\""
            + (f" ({count} entit{'ies' if count != 1 else 'y'})" if count else "")
        )
        summary = f"From {sender}: {(data.get('body_preview') or '')[:240]}"
        out.append({
            "id": f"email_mentions:{pid}",
            "kind": "email_mentions",
            "title": title,
            "summary": summary,
            "severity": severity,
            "created_at": data.get("detected_at") or "",
            "approve_url": f"/api/email/pending-mentions/{pid}/approve",
            "reject_url":  f"/api/email/pending-mentions/{pid}/reject",
            # There is no /email page (the link used to land on a silent
            # redirect to /dashboard); the proposal inspector IS the detail.
            "deep_link":   _app_link("/proposals", proposal=f"email_mentions:{pid}"),
            "payload": data,
        })
    return out


def _load_contact_proposals(vault_dir: Path) -> list[dict[str, Any]]:
    """Phase 5 second-brain — pending contact-approval proposals.

    Each pending file at ``<vault>/agntspace/memory/pending/contact-proposals/<id>.json``
    is one Google contact whose name didn't resolve to an existing
    entity. User reviews; approve registers the contact as a `person`
    entity; reject drops a marker so future syncs don't re-propose.
    """
    out: list[dict[str, Any]] = []
    pending_dir = vault_dir / "agntspace" / "memory" / "pending" / "contact-proposals"
    if not pending_dir.is_dir():
        return out
    try:
        files = sorted(
            (f for f in pending_dir.glob("*.json") if not f.name.startswith(".")),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
    except Exception:
        return out
    import json as _json
    for f in files:
        # Skip rejection markers (subdirectory) — only top-level pending files
        if f.parent.name != "contact-proposals":
            continue
        try:
            data = _json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(data, dict):
            continue
        pid = data.get("id") or ""
        if not pid:
            continue
        display_name = data.get("display_name") or "(unknown)"
        emails = data.get("email_addresses") or []
        orgs = data.get("organizations") or []
        # Severity follows email count + org presence: contacts with
        # multiple emails or orgs are likely meaningful (someone you
        # actively interact with) — bumped to medium. Bare-name-only
        # contacts often look like address-book bloat — low severity.
        if len(emails) >= 2 or orgs:
            severity = "medium"
        else:
            severity = "low"
        title = f"New contact: {display_name}"
        if orgs:
            title += f" ({orgs[0]})"
        summary_parts: list[str] = []
        if emails:
            summary_parts.append(f"Emails: {', '.join(emails[:3])}")
        if orgs:
            summary_parts.append(f"Org: {orgs[0]}")
        if data.get("phone_numbers"):
            summary_parts.append(f"Phone: {data['phone_numbers'][0]}")
        summary = " · ".join(summary_parts) or "(no details)"
        out.append({
            "id": f"contact:{pid}",
            "kind": "contact",
            "title": title,
            "summary": summary,
            "severity": severity,
            "created_at": data.get("detected_at") or "",
            "approve_url": f"/api/contacts/pending/{pid}/approve",
            "reject_url":  f"/api/contacts/pending/{pid}/reject",
            # Approved cards land in the contacts collection, browsed at
            # the /contacts address book (a real page since v3 2026-08-27;
            # it was a dead .gitkeep route before v1 re-pointed this at
            # /collections/contacts as the interim target).
            "deep_link":   "/contacts",
            "payload": data,
        })
    return out


def _load_action_plan(vault_dir: Path) -> list[dict[str, Any]]:
    """Healer-generated agent fix proposals from the action plan."""
    plan_path = (
        vault_dir / "agntspace" / "system" / "logs" / "simulation" / "action-plan.json"
    )
    if not plan_path.is_file():
        return []
    try:
        import json
        data = json.loads(plan_path.read_text(encoding="utf-8")) or {}
    except Exception:
        return []
    items = data.get("items") if isinstance(data, dict) else data
    if not isinstance(items, list):
        return []
    out: list[dict[str, Any]] = []
    for it in items:
        if not isinstance(it, dict):
            continue
        # Only pending action-plan items are actionable. `approved` means the
        # per-item route accepted the decision but could not auto-apply the
        # suggested fix; rendering it again produces a button that can only
        # return "already processed". Historical terminal states belong on
        # the simulation page, not in the pending inbox.
        if it.get("status") != "pending":
            continue
        what = it.get("what") or it.get("title") or "Agent fix"
        raw_id = str(it.get("id", ""))
        # Each card is ONE plan item, so Approve/Reject must scope to THAT item.
        # The bodyless `/plan/heal` this used to point at heals EVERY pending
        # auto-fixable item, so approving one card silently applied all of them
        # (a Rule-28 over-action). The per-item `/plan/approve` and `/plan/reject`
        # routes take `{item_id}` in the body; the inbox sends it via
        # `approve_body`/`reject_body`. The /agents Simulate tab keeps its own
        # bulk "heal everything" button on `/plan/heal`.
        out.append({
            "id": f"agent_action_plan:{raw_id}",
            "kind": "agent_action_plan",
            "title": f"Agent fix: {what}",
            "summary": (it.get("why") or "") or "Agent health check found an issue",
            "severity": "medium",
            "created_at": it.get("created_at") or "",
            "approve_url": "/api/orchestrator/simulate/plan/approve",
            "reject_url":  "/api/orchestrator/simulate/plan/reject",
            "approve_body": {"item_id": raw_id},
            "reject_body":  {"item_id": raw_id},
            "deep_link":   _app_link("/agents", view="simulate"),
            "payload": it,
        })
    return out


# ── Aggregator route ────────────────────────────────────────────────


def _resolve_vault_root(vault) -> Path | None:
    """``app.state.vault.vault_dir`` returns the ``agntspace/`` SUBDIR
    (e.g. ``<root>/agntspace``), but the loaders below need the vault
    ROOT (e.g. ``<root>``). The root is the subdir's parent. Callers
    using the wiki taxonomy proposals route hit the same gotcha — so
    we centralize the resolution here.
    """
    vd = getattr(vault, "vault_dir", None)
    if vd is None:
        return None
    p = Path(vd)
    return p.parent if p.name == "agntspace" else p


async def aggregate_pending_proposals(
    *,
    vault: Any,
    graph: Any = None,
    dispatch_state: Any = None,
    research_store: Any = None,
    semantics: Any = None,
) -> dict[str, Any]:
    """Aggregate every substrate's pending proposals into one feed.

    Request-INDEPENDENT core (extracted 2026-07-02, agent-parity batch) so
    both the HTTP route below AND the ``list_pending_proposals`` agent tool
    share ONE aggregation path — the agent's "anything for me to review?"
    answer and the /proposals page can never disagree (Rule 20).

    Returns ``{items, total, shown, by_kind, by_severity, capped, has_more}``.
    Each item carries a ``kind`` discriminator + per-substrate approve/reject
    URLs.

    ``total`` and ``by_kind`` count what is PENDING; ``shown`` counts the rows
    in ``items``. They differ for capped kinds (``kinds.yaml: inbox_cap``),
    which return their newest few and declare their true count via
    ``kind_total`` — see :data:`_KIND_TOTAL_FIELD` for why counting the rows
    instead was a Rule-20 violation with a real user-visible symptom.

    ``semantics`` (a ``ProposalSemanticsCatalog``) stamps each item with what
    its two buttons actually do. Annotating HERE rather than in the route is
    what makes it true everywhere at once — the agent tool reads the same
    rows, so it can no longer describe Approve one way while the card says
    another. Omitting it leaves rows un-annotated rather than guessing.

    Rule 20: ``total`` is a true count, not ``len(items)`` after slicing.
    Rule 21: this is the unified inbox surface for all proposal types.
    """
    vault_dir = _resolve_vault_root(vault)
    if vault_dir is None:
        return {
            "items": [], "total": 0, "shown": 0,
            "by_kind": {}, "by_severity": {}, "capped": {}, "has_more": False,
        }

    # A cap of None means "do not cap" — and THREE different situations used to
    # produce it in total silence: no catalog passed, a catalog that loaded
    # NOTHING, and a kind that genuinely declares no cap. Only the third is
    # normal, so the pathological two now announce themselves ONCE per
    # aggregation. Until they did, a failure to READ the policy was
    # indistinguishable from a policy saying "show everything", which is why an
    # intermittent uncapped inbox (2026-08-02, reproducible only at full
    # ~19k-test suite scale) could not be diagnosed from its own logs: the
    # failure carried no log output at all, because nothing on this path logged.
    #
    # `semantics is None` is deliberately NOT a warning: `activity/
    # pending_reviews.py` omits it on purpose (it wants counts, not cards), and
    # warning there would be noise on a legitimate caller.
    _catalog_state = "wired"
    if semantics is None:
        _catalog_state = "absent"
        log.debug(
            "proposals: no semantics catalog passed — every kind is uncapped "
            "(legitimate for counts-only callers)"
        )
    else:
        try:
            _known_kinds = semantics.known_kinds()
        except Exception:
            _known_kinds = frozenset()
            log.warning(
                "proposals: semantics catalog could not enumerate its kinds — "
                "every kind will be UNCAPPED",
                exc_info=True,
            )
        if not _known_kinds:
            # The pathological silent case: a catalog object exists, so the
            # `is None` guard passes, but it holds nothing — every lookup
            # returns None and the whole inbox is uncapped with no error
            # anywhere. This is the shape that matches the 2026-08-02 failure.
            _catalog_state = "empty"
            log.warning(
                "proposals: semantics catalog is EMPTY (kinds.yaml unreadable "
                "or unparseable) — every kind is UNCAPPED and capped surfaces "
                "will show their full backlog"
            )

    def _cap(kind: str) -> int | None:
        """Per-kind inbox volume limit, from the semantics YAML (Rule 12).

        Content-review kinds (reflections, memory consolidations) have their
        OWN full review page, and a real vault held 96 pending reflections at
        once — enough to bury every actual proposal. Capped kinds state the
        true pending count on each card, so the backlog is visible without
        the inbox becoming useless. No catalog means no cap: showing too much
        is recoverable, silently hiding proposals is not.

        Returning None stays the safe behaviour in every failure mode; what
        changed is that the failure modes now SAY SO (see above).
        """
        if semantics is None:
            return None
        try:
            return semantics.inbox_cap(kind)
        except Exception:
            # Was log.debug, which meant a broken lookup left no trace at the
            # default level. A raising cap lookup is never normal.
            log.warning(
                "proposals: inbox cap lookup failed for kind %r — it will be "
                "UNCAPPED",
                kind,
                exc_info=True,
            )
            return None

    items: list[dict[str, Any]] = []

    # 17 substrate loaders. Each is a sync filesystem walk (or sync graph
    # query) + json parse — I/O-bound with the GIL released during file
    # ops. Pre-2026-05-18 this ran SEQUENTIALLY inside an async route,
    # blocking the event loop for the duration of all 17 walks. Now: each
    # loader runs in a worker thread via asyncio.to_thread + every loader
    # fans out in parallel via asyncio.gather(return_exceptions=True). A
    # broken substrate (gather catches its exception) doesn't blank the
    # inbox — the inbox just renders without that substrate's items.
    loaders: list[tuple[str, Any]] = [
        ("taxonomy", lambda: _load_taxonomy_proposals(vault_dir)),
        ("skill_drafts", lambda: _load_skill_drafts(vault_dir)),
        ("skill_sync", lambda: _load_skill_sync_pending(vault_dir)),
        ("skill_revisions", lambda: _load_skill_revisions(vault_dir)),
        ("dream_review", lambda: _load_dream_review(graph)),
        ("rejected_beliefs", lambda: _load_rejected_beliefs(graph)),
        ("stale_review", lambda: _load_stale_review(graph)),
        ("redundant_edges", lambda: _load_redundant_edges(graph)),
        ("reflection_pending", lambda: _load_reflection_pending(vault_dir, _cap("reflection_pending"))),
        ("relationship_pending", lambda: _load_relationship_pending(vault_dir)),
        ("memory_pending", lambda: _load_memory_pending(vault_dir, _cap("memory_pending"))),
        ("action_plan", lambda: _load_action_plan(vault_dir)),
        # Rule 21 follow-throughs — capability-gap proposals
        ("missing_tool", lambda: _load_capability_proposals(vault_dir, "tool")),
        ("missing_agent", lambda: _load_capability_proposals(vault_dir, "agent")),
        ("missing_contract_action", lambda: _load_capability_proposals(vault_dir, "contract-action")),
        ("contract_drift", lambda: _load_capability_proposals(vault_dir, "contract-drift")),
        # 2026-07-20 — orphan ledger category slugs → adoption proposals
        ("corporate_action", lambda: _load_capability_proposals(vault_dir, "corporate-action")),
        ("dividend_event", lambda: _load_capability_proposals(vault_dir, "dividend-event")),
        ("market_data_gap", lambda: _load_capability_proposals(vault_dir, "market-data-gap")),
        ("category_orphan", lambda: _load_capability_proposals(vault_dir, "category-orphan")),
        ("email_style_rule", lambda: _load_capability_proposals(vault_dir, "email-style-rule")),
        ("video_style_rule", lambda: _load_capability_proposals(vault_dir, "video-style-rule")),
        ("video_style_study", lambda: _load_capability_proposals(vault_dir, "video-style-study")),
        # 2026-09-01 — duplicate-audit summary card (deep-links to /finance/duplicates)
        ("finance_duplicate", lambda: _load_capability_proposals(vault_dir, "finance-duplicate")),
        # 2026-08-27 (people v2) — evidenced persons with no contact card
        ("contact_candidate", lambda: _load_capability_proposals(vault_dir, "contact-candidate")),
        ("uncategorized_line", lambda: _load_capability_proposals(vault_dir, "uncategorized-line")),
        # 2026-07-25 — unmapped extractor predicates → add-predicate proposals
        ("ontology_predicate", lambda: _load_capability_proposals(vault_dir, "ontology-predicate")),
        # 2026-07-29 — one subject split across taxonomy buckets → merge review
        ("duplicate_article", lambda: _load_capability_proposals(vault_dir, "duplicate-article")),
        # 2026-11-23 — two subject articles under one slug → fold in or separate
        ("shared_slug", lambda: _load_capability_proposals(vault_dir, "shared-slug")),
        ("library_duplicates", lambda: _load_capability_proposals(vault_dir, "library-duplicates")),
        ("pseudo_entity_stub", lambda: _load_capability_proposals(vault_dir, "pseudo-entity-stub")),
        # 2026-07-27 — date-bound open loops → calendar-entry proposals
        ("calendar_promotion", lambda: _load_capability_proposals(vault_dir, "calendar-promotion")),
        # 2026-07-27 - overlapping calendar entries -> reschedule proposals
        ("calendar_overbooking", lambda: _load_capability_proposals(vault_dir, "calendar-overbooking")),
        # 2026-07-27 (Rule 26) — recurring failures only code can fix
        ("remediation_gap", lambda: _load_capability_proposals(vault_dir, "remediation-gap")),
        ("skill_completeness", lambda: _load_capability_proposals(vault_dir, "skill-completeness")),
        # Hermes-borrow #3 (2026-05-16 night) — long-untouched active skills
        ("stale_skill", lambda: _load_capability_proposals(vault_dir, "stale-skill")),
        # P5.2 Phase 1 (2026-05-20 night) — operational behavior anomalies
        ("agent_anomaly", lambda: _load_capability_proposals(vault_dir, "agent-anomaly")),
        # 2026-06-11 — split-brain entity merge proposals (entity-identity)
        ("entity_identity", lambda: _load_capability_proposals(vault_dir, "entity-identity")),
        # 2026-07-07 — audit Phase 1b entity retype proposals (mistyped persons)
        ("entity_retype", lambda: _load_capability_proposals(vault_dir, "entity-retype")),
        # 2026-06-16 — auto-learned per-merchant extraction hints
        ("merchant_hint", lambda: _load_capability_proposals(vault_dir, "merchant-hint")),
        # 2026-06-28 — auto-learned buyer-vs-seller receipt exemplars
        ("receipt_exemplar", lambda: _load_capability_proposals(vault_dir, "receipt-exemplar")),
        # 2026-07-02 — model-catalog freshness (stale provider lineups)
        ("model_catalog", lambda: _load_capability_proposals(vault_dir, "model-catalog")),
        # 2026-09-11 — local models on offer the capability table cannot describe
        ("model_market", lambda: _load_capability_proposals(vault_dir, "model-market")),
        # 2026-10-02 — cloud model releases the model-routing catalog does not name
        ("model_release", lambda: _load_capability_proposals(vault_dir, "model-release")),
        # 2026-09-02 (bots A2) — integrations the agent needed and could not use
        ("integration_gap", lambda: _load_capability_proposals(vault_dir, "integration-gap")),
        # 2026-11-19 — the CI lesson loop: repeated failures with no lesson, guards that did not hold
        ("lesson_gap", lambda: _load_lesson_gap(vault_dir)),
        ("guard_not_held", lambda: _load_capability_proposals(vault_dir, "guard-not-held")),
        ("routine_suggestion", lambda: _load_capability_proposals(vault_dir, "routine-suggestion")),
        ("unused_app", lambda: _load_capability_proposals(vault_dir, "unused-app")),
        # 2026-09-03 (bots B2) — stale signed-in sites in the agent browser
        ("site_session_stale", lambda: _load_capability_proposals(vault_dir, "site-session-stale")),
        # 2026-09-07 (bots B6) — routines blocked while the computer was off
        ("routine_blocked_offline", lambda: _load_capability_proposals(vault_dir, "routine-blocked-offline")),
        # 2026-08-12 — model health (a routed-to model is measurably failing)
        ("model_health", lambda: _load_capability_proposals(vault_dir, "model-health")),
        # 2026-08-12 — local Ollama model has a newer version upstream
        ("ollama_model_update", lambda: _load_capability_proposals(vault_dir, "ollama-model-update")),
        # 2026-07-15 — feature liveness (shipped subsystems producing nothing)
        ("feature_liveness", lambda: _load_capability_proposals(vault_dir, "feature-liveness")),
        # Phase 3 second-brain — email mention approval queue (privacy gate)
        ("email_mentions", lambda: _load_email_mention_proposals(vault_dir)),
        # Phase 5 second-brain — Google Contacts approval queue (privacy gate)
        ("contact", lambda: _load_contact_proposals(vault_dir)),
        # Phase 6 (2026-04-30) — dispatch-failure proposals (Rule 21 closure
        # for the dispatch state machine). Dormant per-KB rows surface as
        # "KB stuck — approve retry or dismiss for cooldown" actions.
        ("dispatch_failure", lambda: _load_dispatch_failures(dispatch_state)),
        # S3.B — research_update proposals from research-deep synthesis.
        # One proposal per Recommended Vault Updates bullet. User one-clicks
        # approve / reject; the synthesis page itself stays in the vault.
        ("research_update", lambda: _load_research_update_proposals(research_store)),
    ]

    # Parallel off-loop execution. gather + return_exceptions so one
    # broken loader doesn't kill the whole inbox.
    loader_names = [name for name, _ in loaders]
    loader_results = await asyncio.gather(
        *(asyncio.to_thread(call) for _, call in loaders),
        return_exceptions=True,
    )
    for loader_name, result in zip(loader_names, loader_results, strict=False):
        if isinstance(result, BaseException):
            log.debug("proposals loader %s failed: %s", loader_name, result)
            continue
        try:
            items.extend(result or [])
        except Exception as e:
            log.debug("proposals loader %s yielded non-iterable: %s", loader_name, e)

    # Sort newest-first; missing created_at sorts to the end.
    items.sort(key=lambda x: (x.get("created_at") or ""), reverse=True)

    # Rule 26 — stamp what each button really does, for every loader at once.
    # A kind with no entry is left alone: an invented "Approve / Reject"
    # description would be actively harmful on the inverted kinds, where
    # Reject is the destructive action (`redundant_edge`, `stale_triple`).
    annotate_proposal_semantics(items, semantics)

    by_kind, by_severity, capped, inexact_kinds = _true_counts(items)

    total = sum(by_kind.values())
    return {
        "items": items,
        "total": total,
        "shown": len(items),
        "by_kind": by_kind,
        "by_severity": by_severity,
        # Which kinds are showing less than they have, and how much less.
        # The UI needs this to facet its filter counts correctly and to say
        # "5 of 14" instead of implying the list is everything.
        "capped": capped,
        # Whether `total` is the truth or a floor. False when a graph-backed
        # queue came back at exactly its read limit and may be hiding more —
        # see `_KIND_INEXACT_FIELD`. A reader that prints `total` as a bare
        # number MUST render "N+" when this is False (Rule 20).
        "exact": not inexact_kinds,
        "inexact_kinds": inexact_kinds,
        "has_more": total > len(items),
    }


@router.get("")  # GET /api/proposals
async def list_proposals(request: Request) -> dict[str, Any]:
    """Thin HTTP wrapper over ``aggregate_pending_proposals`` — see there."""
    return await aggregate_pending_proposals(
        vault=getattr(request.app.state, "vault", None),
        graph=getattr(request.app.state, "knowledge_graph", None),
        dispatch_state=getattr(request.app.state, "dispatch_state", None),
        research_store=getattr(request.app.state, "research_proposal_store", None),
        semantics=getattr(request.app.state, "proposal_semantics", None),
    )


# ui-exempt:agent-only is NOT claimed here — this IS the user-facing read the
# inbox's "View" control calls. See `ProposalInspectorBody`.
@router.get("/{proposal_id}/preview")
async def preview_proposal(proposal_id: str, request: Request) -> dict[str, Any]:
    """The document a document-shaped proposal is asking about.

    Rule 29: a card that reports an outcome must let the user SEE it and act
    on it. Five reflection cards with one distinct title between them let the
    owner do neither — hence "how can I approve without seeing them".

    Returns the row's own title / approve+reject URLs alongside the full
    text, so the viewer needs no second request and cannot describe the
    buttons differently from the card that opened it.
    """
    kind = proposal_id.split(":", 1)[0]
    loader = _PREVIEW_LOADERS.get(kind)
    if loader is None:
        raise HTTPException(
            404,
            f"'{kind}' proposals have no document to preview. "
            f"Previewable kinds: {', '.join(sorted(_PREVIEW_LOADERS))}.",
        )

    vault_dir = _resolve_vault_root(getattr(request.app.state, "vault", None))
    if vault_dir is None:
        raise HTTPException(503, "No vault is configured.")

    rows = await asyncio.to_thread(loader, vault_dir)
    row = next((r for r in rows if r.get("id") == proposal_id), None)
    if row is None:
        # Pending proposals disappear when they are decided, so "gone" is a
        # normal outcome of someone else approving it — say that, rather than
        # a bare 404 the user has to interpret (Rule 26).
        raise HTTPException(
            404,
            "That proposal is no longer pending — it may have been approved "
            "or rejected already. Refresh to see what is left.",
        )

    logical = str(row.get("payload", {}).get("preview_path") or "")
    if not logical:
        raise HTTPException(500, f"'{kind}' declares a preview but names no file.")

    from agntspace.vault.paths import VaultPaths

    path = VaultPaths(vault_dir).resolve(logical)
    try:
        raw = await asyncio.to_thread(path.read_text, encoding="utf-8", errors="replace")
    except OSError as exc:
        raise HTTPException(404, f"Could not read {logical}: {exc}") from exc

    # The SAME semantics block the card carries, stamped by the same shared
    # annotator. Opening the document must not drop the explanation of what
    # the two buttons do (Rule 21's "every proposal kind declares what its
    # buttons do") — a viewer that re-labels them is the fourth hand-kept
    # per-kind table this codebase has had to delete.
    annotate_proposal_semantics(
        [row], getattr(request.app.state, "proposal_semantics", None)
    )

    return {
        "id": proposal_id,
        "kind": kind,
        "title": row.get("title", ""),
        "path": logical,
        "content": _strip_frontmatter(raw).strip(),
        "approve_url": row.get("approve_url", ""),
        "reject_url": row.get("reject_url", ""),
		"skill": str(row.get("payload", {}).get("skill") or "") or None,
        # Rule 26 — why this is in front of you, and what only code can fix.
        # The panel renders the identical block the list card does.
        "cause": row.get("cause", "") or row.get("summary", ""),
        "semantics": row.get("semantics"),
    }


# ── Unified refresh-all (2026-04-29 noise-reduction follow-through) ──


# Detector attribute → capability-proposals kind. Taxonomy uses its own
# pending module (predates capability_proposals) and is handled out-of-band.
_CAPABILITY_DETECTORS: tuple[tuple[str, str], ...] = (
    ("missing_tool_detector", "tool"),
    ("missing_agent_detector", "agent"),
    ("missing_contract_action_detector", "contract-action"),
    ("contract_drift_detector", "contract-drift"),
    ("corporate_action_detector", "corporate-action"),
    ("market_data_gap_detector", "market-data-gap"),
    ("falsifier_watch_detector", "falsifier-breach"),
    ("category_orphan_detector", "category-orphan"),
    ("finance_duplicate_detector", "finance-duplicate"),
    ("uncategorized_line_detector", "uncategorized-line"),
    ("ontology_gap_detector", "ontology-predicate"),
    ("calendar_promotion_detector", "calendar-promotion"),
    ("overbooking_detector", "calendar-overbooking"),
    ("remediation_gap_detector", "remediation-gap"),
    ("skill_completeness_detector", "skill-completeness"),
    ("model_catalog_detector", "model-catalog"),
    ("model_market_detector", "model-market"),
    ("model_release_detector", "model-release"),
    ("model_health_detector", "model-health"),
    ("ollama_update_detector", "ollama-model-update"),
    ("feature_liveness_detector", "feature-liveness"),
)


@router.post("/refresh-all")
async def refresh_all_proposals(request: Request) -> dict[str, Any]:
    """Wipe stale capability-gap pendings + re-run every detector NOW.

    Useful after a noise-reduction config change (raising a threshold
    floor, extending an exemption list) — the YAML edit only affects
    NEW proposals, but the user wants the EXISTING pile cleared
    immediately, not after the next 24h heartbeat scan.

    Runs every wired detector in sequence:
      * taxonomy_orphan_detector (own pending dir)
      * missing_tool_detector / missing_agent_detector /
        missing_contract_action_detector / skill_completeness_detector
        (capability_proposals module)

    For each detector, clears every pending of its kind, then calls
    ``detect_and_propose()`` so the queue regenerates with current
    YAML thresholds.

    Body: none. Returns aggregate report::

        {
            "cleared_total": N,
            "written_total": M,
            "by_kind": {
                "tool":            {"cleared": .., "written": ..},
                "agent":           {"cleared": .., "written": ..},
                "contract-action": {"cleared": .., "written": ..},
                "skill-completeness": {"cleared": .., "written": ..},
                "taxonomy":        {"cleared": .., "written": ..},
            },
            "errors": [{"kind": "...", "error": "..."}],
        }

    Per-kind ``"cleared"`` counts proposals removed BEFORE re-detection.
    Per-kind ``"written"`` counts proposals emitted by the fresh run.
    Net change for the unified inbox is approximately ``written - cleared``;
    if the noise floor was raised, expect ``written << cleared``.
    """
    vault = getattr(request.app.state, "vault", None)
    vault_dir = _resolve_vault_root(vault)
    if vault_dir is None:
        raise HTTPException(503, detail="vault unavailable")

    state = request.app.state

    by_kind: dict[str, dict[str, Any]] = {}
    cleared_total = 0
    written_total = 0
    errors: list[dict[str, str]] = []

    # ── Capability-proposal detectors ─────────────────────────────────
    from agntspace.automation.capability_proposals import (
        list_pending as cap_list_pending,
    )
    from agntspace.automation.capability_proposals import (
        reject_proposal as cap_reject,
    )
    for attr, kind in _CAPABILITY_DETECTORS:
        detector = getattr(state, attr, None)
        if detector is None:
            errors.append({"kind": kind, "error": "detector_unavailable"})
            continue

        cleared = 0
        try:
            for p in cap_list_pending(vault_dir, kind):
                if cap_reject(vault_dir, kind, p.proposal_id):
                    cleared += 1
        except Exception as exc:
            errors.append({"kind": kind, "error": f"clear_failed: {exc}"})

        written = 0
        report: dict[str, Any] = {}
        try:
            report = await detector.detect_and_propose() or {}
            written = int(report.get("proposals_written") or 0)
        except Exception as exc:
            errors.append({"kind": kind, "error": f"detect_failed: {exc}"})

        # Strip the heavy "proposals" array from the per-kind summary
        # (full payloads are still on disk; the user reads them via
        # GET /api/proposals).
        slim_report = {k: v for k, v in report.items() if k != "proposals"}
        by_kind[kind] = {
            "cleared": cleared,
            "written": written,
            **slim_report,
        }
        cleared_total += cleared
        written_total += written

    # ── Taxonomy orphan detector (own pending module) ────────────────
    taxonomy = getattr(state, "taxonomy_orphan_detector", None)
    if taxonomy is not None:
        cleared = 0
        try:
            from agntspace.kb.taxonomy_proposals import (
                list_pending as tax_list,
            )
            from agntspace.kb.taxonomy_proposals import (
                reject_proposal as tax_reject,
            )
            for p in tax_list(vault_dir):
                if tax_reject(vault_dir, p.proposal_id):
                    cleared += 1
        except Exception as exc:
            errors.append({"kind": "taxonomy", "error": f"clear_failed: {exc}"})

        written = 0
        report = {}
        try:
            report = await taxonomy.detect_and_propose() or {}
            written = int(report.get("proposals_written") or 0)
        except Exception as exc:
            errors.append({"kind": "taxonomy", "error": f"detect_failed: {exc}"})

        slim_report = {k: v for k, v in report.items() if k != "proposals"}
        by_kind["taxonomy"] = {
            "cleared": cleared,
            "written": written,
            **slim_report,
        }
        cleared_total += cleared
        written_total += written

    # ── High-importance activity event so /activity surfaces the sweep ──
    activity = getattr(state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(
                category="agent",
                action="proposals_refresh_all",
                summary=(
                    f"User cleared {cleared_total} stale proposal(s) and "
                    f"re-ran every detector → {written_total} fresh "
                    f"proposal(s) under current thresholds."
                ),
                details={
                    "cleared_total": cleared_total,
                    "written_total": written_total,
                    "by_kind": by_kind,
                    "errors": errors[:5],
                },
                importance="high",
            )
        except Exception:
            pass

    return {
        "cleared_total": cleared_total,
        "written_total": written_total,
        "by_kind": by_kind,
        "errors": errors,
    }
