"""Relationship profile API — read, update, and view activity context."""

from __future__ import annotations

import logging
import re

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.vault.reader import dump_frontmatter

log = logging.getLogger(__name__)

router = APIRouter(prefix="/relationship", tags=["relationship"])


def _learning_context(request: Request):  # noqa: ANN202
    """Return the shared correction store and shipped config, or ``None``."""
    from agntspace.memory import relationship_learning as rl

    vp = getattr(request.app.state, "vault_paths", None)
    if vp is None:
        return None
    return (
        rl,
        vp.resolve("system/relationship-insight-learning"),
        rl.resolve_config(getattr(request.app.state, "skills", None)),
    )


def _reattach_frontmatter(metadata: dict | None, body: str) -> str:
    """Re-attach a document's frontmatter to an edited BODY.

    ``VaultReader`` splits the ``---`` block off into ``doc.metadata`` and
    returns ``doc.content`` as the body only. A writer that saves the edited
    body back therefore DROPS the frontmatter (measured 2026-09-25:
    RELATIONSHIP.md lost its ``type``/``author``/``description`` block on the
    first insight edit). Re-emit it — but never a bare ``{}`` block, so a file
    that legitimately has no frontmatter stays clean.
    """
    if metadata:
        return dump_frontmatter(metadata, body)
    return body


class RelationshipSection(BaseModel):
    name: str
    content: str
    item_count: int


class RelationshipResponse(BaseModel):
    content: str
    sections: list[RelationshipSection]
    metadata: dict
    activity_context: str
    last_evolved: str | None


class RelationshipUpdateRequest(BaseModel):
    content: str


class SectionInsightRequest(BaseModel):
    section: str
    insight: str
    action: str = "add"  # "add", "remove", or "replace"
    # Only used when action == "replace": the new line content that
    # replaces matched lines. Substring match is the same as "remove".
    replacement: str = ""


def _parse_sections(content: str) -> list[RelationshipSection]:
    """Parse RELATIONSHIP.md into sections."""
    sections: list[RelationshipSection] = []
    current_name = ""
    current_lines: list[str] = []

    for line in content.split("\n"):
        if line.strip().startswith("## "):
            if current_name:
                body = "\n".join(current_lines).strip()
                # Count non-empty, non-hint lines as items
                items = [
                    ln for ln in current_lines
                    if ln.strip()
                    and not (ln.strip().startswith("*") and ln.strip().endswith("*"))
                ]
                sections.append(RelationshipSection(
                    name=current_name, content=body, item_count=len(items),
                ))
            current_name = line.strip().lstrip("# ").strip()
            current_lines = []
        elif current_name:
            current_lines.append(line)

    # Last section
    if current_name:
        body = "\n".join(current_lines).strip()
        items = [
            ln for ln in current_lines
            if ln.strip()
            and not (ln.strip().startswith("*") and ln.strip().endswith("*"))
        ]
        sections.append(RelationshipSection(
            name=current_name, content=body, item_count=len(items),
        ))

    return sections


@router.get("")
async def get_relationship(request: Request) -> RelationshipResponse:
    """Get RELATIONSHIP.md with parsed sections and live activity context."""
    vault = request.app.state.vault
    rel_path = "system/identity/RELATIONSHIP.md"

    try:
        doc = vault.read(rel_path)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="RELATIONSHIP.md not found") from exc

    content = doc.content or ""
    sections = _parse_sections(content)
    metadata = doc.metadata or {}

    # Live activity context
    activity_context = ""
    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        try:
            activity_context = activity.get_relationship_context()
        except Exception:
            pass

    # Try to find last evolution date from the content
    last_evolved = None
    date_matches = re.findall(r"\[(\d{4}-\d{2}-\d{2})\]", content)
    if date_matches:
        last_evolved = max(date_matches)

    return RelationshipResponse(
        content=content,
        sections=sections,
        metadata=metadata,
        activity_context=activity_context,
        last_evolved=last_evolved,
    )


@router.put("")
async def update_relationship(request: Request, body: RelationshipUpdateRequest) -> RelationshipResponse:
    """Update the full RELATIONSHIP.md content."""
    writer = request.app.state.writer
    vault = request.app.state.vault
    rel_path = "system/identity/RELATIONSHIP.md"

    try:
        before = (vault.read(rel_path).content or "")
    except Exception:
        before = ""

    await writer.awrite(rel_path, body.content, trust_reason="user_edit_relationship")

    # Rule 27 — a full control-panel edit corrects the agent-authored model.
    # Capture only changed/deleted facts; new facts are fills, not evidence
    # that a prior suggestion was wrong. Fail-soft so learning can never block
    # the user's edit.
    try:
        learning = _learning_context(request)
        if learning is not None:
            rl, store, cfg = learning
            rl.record_document_correction(
                store, before=before, after=body.content,
                keep=int(cfg.get("keep", 40)),
            )
    except Exception:
        log.debug("relationship document correction not captured", exc_info=True)

    # Log activity
    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        try:
            activity.log(
                category="user_override",
                action="relationship_edited",
                summary="User edited RELATIONSHIP.md via control panel",
                details={"lines": len(body.content.split("\n"))},
                importance="medium",
            )
        except Exception:
            pass

    # Read back
    doc = vault.read(rel_path)
    content = doc.content or ""
    sections = _parse_sections(content)

    activity_context = ""
    if activity:
        try:
            activity_context = activity.get_relationship_context()
        except Exception:
            pass

    last_evolved = None
    date_matches = re.findall(r"\[(\d{4}-\d{2}-\d{2})\]", content)
    if date_matches:
        last_evolved = max(date_matches)

    return RelationshipResponse(
        content=content,
        sections=sections,
        metadata=doc.metadata or {},
        activity_context=activity_context,
        last_evolved=last_evolved,
    )


@router.post("/insight")
async def add_relationship_insight(request: Request, body: SectionInsightRequest) -> dict:
    """Add, remove, or replace a single insight in a specific section.

    Actions:
      - ``add``: appends ``- {insight}`` to the section, removing any
        placeholder hint line if it was the only content.
      - ``remove``: drops every line whose lowercase form contains the
        lowercase ``insight`` substring. Caller passes the FULL raw line
        (without leading ``- ``) to avoid collateral-removing siblings
        with overlapping text.
      - ``replace``: same substring match as ``remove``, but replaces each
        matched ``- ...`` line with ``- {replacement}`` atomically in a
        single write. Closes the remove-then-add atomicity caveat that
        prior versions of this route forced the UI to live with.
    """
    vault = request.app.state.vault
    writer = request.app.state.writer
    rel_path = "system/identity/RELATIONSHIP.md"

    if body.action not in {"add", "remove", "replace"}:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown action '{body.action}'. Expected one of: add, remove, replace.",
        )
    if body.action == "replace" and not body.replacement.strip():
        # An empty replacement on `replace` would silently delete the
        # matched line — caller should use `remove` for that. Refuse
        # rather than do the destructive thing by accident.
        raise HTTPException(
            status_code=400,
            detail="action='replace' requires a non-empty 'replacement' field.",
        )

    try:
        doc = vault.read(rel_path)
        content = doc.content or ""
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="RELATIONSHIP.md not found") from exc

    heading = f"## {body.section}"
    if heading not in content:
        raise HTTPException(status_code=400, detail=f"Section '{body.section}' not found")

    lines = content.split("\n")
    result_lines: list[str] = []
    in_section = False
    inserted = False
    matched_count = 0  # number of lines remove/replace acted on

    insight_lc = body.insight.lower()
    replacement_line = f"- {body.replacement.strip()}" if body.action == "replace" else None

    for line in lines:
        if line.strip().startswith("## "):
            if in_section and body.action == "add" and not inserted:
                result_lines.append(f"- {body.insight}")
                result_lines.append("")
                inserted = True
            in_section = line.strip() == heading
        # remove + replace share the substring-match rule.
        if in_section and body.action in {"remove", "replace"} and insight_lc in line.lower():
            if body.action == "remove":
                matched_count += 1
                continue
            # replace: only act on list-item lines (`- ...`) so we never
            # accidentally rewrite a placeholder hint / blank / header line
            # whose text happens to contain the substring.
            stripped = line.strip()
            if stripped.startswith("- "):
                result_lines.append(replacement_line or line)
                matched_count += 1
                continue
        result_lines.append(line)

    if in_section and body.action == "add" and not inserted:
        # Remove placeholder hint
        while result_lines and result_lines[-1].strip() == "":
            result_lines.pop()
        if result_lines and result_lines[-1].strip().startswith("*") and result_lines[-1].strip().endswith("*"):
            result_lines.pop()
        result_lines.append(f"- {body.insight}")
        result_lines.append("")

    new_content = _reattach_frontmatter(doc.metadata, "\n".join(result_lines))
    await writer.awrite(rel_path, new_content, trust_reason="user_relationship_insight")

    # Rule 27 — CAPTURE. A `replace` is the user rewriting a sentence we wrote
    # about them, and a `remove` is them rejecting one outright; both are the
    # most direct correction anyone can make to a model of themselves, and both
    # used to end at the activity event below. `add` records nothing on
    # purpose: we never proposed it, so there is nothing we got wrong.
    # Best-effort throughout — editing your own relationship file must never
    # fail because a learning store did.
    try:
        learning = _learning_context(request)
        if learning is not None:
            rl, store, cfg = learning
            rl.record_insight_correction(
                store,
                action=body.action,
                insight=body.insight,
                replacement=body.replacement or "",
                keep=int(cfg.get("keep", 40)),
            )
    except Exception:
        log.debug("relationship insight correction not captured", exc_info=True)

    # Log activity
    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        try:
            verb = {
                "add": "added to",
                "remove": "removed from",
                "replace": "replaced in",
            }.get(body.action, body.action)
            activity.log(
                category="user_override",
                action="relationship_insight_edited",
                summary=f"User {verb} {body.section} in RELATIONSHIP.md",
                details={
                    "section": body.section,
                    "action": body.action,
                    "matched": matched_count,
                },
                importance="medium",
            )
        except Exception:
            pass

    return {
        "status": "ok",
        "section": body.section,
        "action": body.action,
        "matched": matched_count,
    }


# ── Pending evolution approval ────────────────────────────────


class PendingEvolution(BaseModel):
    content: str
    date: str | None
    status: str


@router.get("/pending")
async def get_pending_evolution(request: Request) -> PendingEvolution | dict:
    """Get the pending relationship evolution, if any."""
    vault = request.app.state.vault
    pending_path = "memory/pending/relationship-evolution.md"
    try:
        doc = vault.read(pending_path)
    except (FileNotFoundError, Exception):
        return {"content": "", "date": None, "status": "none"}

    content = doc.content or ""
    raw_date = (doc.metadata or {}).get("date")
    # Frontmatter YAML parses `date: 2026-04-19` as datetime.date; coerce to str.
    date = raw_date.isoformat() if hasattr(raw_date, "isoformat") else (raw_date if isinstance(raw_date, str) else None)
    status = (doc.metadata or {}).get("status", "pending")
    return PendingEvolution(content=content, date=date, status=status)


@router.post("/pending/approve")
async def approve_pending_evolution(request: Request) -> dict:
    """Approve the pending evolution — apply it to RELATIONSHIP.md.

    Accepts an optional JSON body with ``content`` to use the user's
    edited version instead of the raw proposal.
    """
    vault = request.app.state.vault
    writer = request.app.state.writer
    pending_path = "memory/pending/relationship-evolution.md"

    try:
        doc = vault.read(pending_path)
    except (FileNotFoundError, Exception) as exc:
        raise HTTPException(status_code=404, detail="No pending evolution") from exc

    # Capture correlation_id from the pending file for evolution feedback.
    _rel_corr_id = str((doc.metadata or {}).get("correlation_id", ""))

    # Use edited content if provided, otherwise use the proposal as-is
    try:
        body = await request.json()
    except Exception:
        body = {}
    edited = body.get("content") if isinstance(body, dict) else None

    original_proposal = doc.content or ""
    proposed = edited if edited is not None else original_proposal
    if not proposed.strip():
        raise HTTPException(status_code=400, detail="Pending evolution is empty")

    # Strip any leftover frontmatter from the proposed content — the
    # actual RELATIONSHIP.md already has its own frontmatter.
    # The proposed content is the full body the LLM returned.
    try:
        current = vault.read("system/identity/RELATIONSHIP.md").content or ""
    except Exception:
        current = ""

    await writer.awrite(
        "system/identity/RELATIONSHIP.md",
        proposed,
        trust_reason="relationship_evolution_approved",
    )

    # Rule 27 — approval is positive evidence; an edited approval also keeps
    # the exact proposal -> accepted correction for the next weekly pass.
    try:
        learning = _learning_context(request)
        if learning is not None:
            rl, store, cfg = learning
            rl.record_evolution_decision(
                store,
                decision="approved",
                current=current,
                proposed=original_proposal,
                accepted=proposed if edited is not None else "",
                keep=int(cfg.get("keep", 40)),
            )
    except Exception:
        log.debug("relationship evolution approval not captured", exc_info=True)

    # Remove the pending file
    import os
    pending_physical = vault._resolve_path(pending_path) if hasattr(vault, "_resolve_path") else None
    if pending_physical and os.path.exists(pending_physical):
        os.unlink(pending_physical)
    else:
        # Fallback: overwrite with empty
        try:
            await writer.awrite(pending_path, "", trust_reason="relationship_pending_cleared")
        except Exception:
            pass

    # Log
    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        try:
            activity.log(
                category="user_override",
                action="relationship_evolution_approved",
                summary="User approved weekly relationship evolution",
                details={"lines": len(proposed.split("\n"))},
                importance="high",
            )
        except Exception:
            pass

    review_history = getattr(request.app.state, "review_history", None)
    if review_history:
        await review_history.record("relationship", "relationship-evolution", "approved",
                                    details={"lines": len(proposed.split("\n"))})

    # Evolution feedback — positive signal on the relationship-evolution run.
    evolution = getattr(request.app.state, "evolution", None)
    if evolution is not None and _rel_corr_id:
        await evolution.record_feedback_by_correlation(_rel_corr_id, 1.0)

    return {"status": "approved", "lines": len(proposed.split("\n"))}


@router.post("/pending/reject")
async def reject_pending_evolution(request: Request) -> dict:
    """Reject the pending evolution — discard it."""
    vault = request.app.state.vault
    writer = request.app.state.writer
    pending_path = "memory/pending/relationship-evolution.md"

    try:
        _reject_doc = vault.read(pending_path)
    except (FileNotFoundError, Exception) as exc:
        raise HTTPException(status_code=404, detail="No pending evolution") from exc

    # Capture correlation_id BEFORE deleting the pending file.
    _reject_corr_id = str((_reject_doc.metadata or {}).get("correlation_id", ""))

    try:
        body = await request.json()
    except Exception:
        body = {}
    reason = body.get("reason", "") if isinstance(body, dict) else ""

    try:
        current = vault.read("system/identity/RELATIONSHIP.md").content or ""
    except Exception:
        current = ""

    # Capture BEFORE deleting the proposal: rejection is binding negative
    # evidence and must prevent an unchanged proposal from recurring.
    try:
        learning = _learning_context(request)
        if learning is not None:
            rl, store, cfg = learning
            rl.record_evolution_decision(
                store,
                decision="rejected",
                current=current,
                proposed=_reject_doc.content or "",
                reason=reason,
                keep=int(cfg.get("keep", 40)),
            )
    except Exception:
        log.debug("relationship evolution rejection not captured", exc_info=True)

    # Remove the pending file
    import os
    pending_physical = vault._resolve_path(pending_path) if hasattr(vault, "_resolve_path") else None
    if pending_physical and os.path.exists(pending_physical):
        os.unlink(pending_physical)
    else:
        try:
            await writer.awrite(pending_path, "", trust_reason="relationship_pending_rejected")
        except Exception:
            pass

    activity = getattr(request.app.state, "activity_logger", None)
    if activity:
        try:
            activity.log(
                category="user_override",
                action="relationship_evolution_rejected",
                summary="User rejected weekly relationship evolution" + (f" — {reason}" if reason else ""),
                details={"reason": reason} if reason else {},
                importance="medium",
            )
        except Exception:
            pass

    # Evolution feedback — rejection signal (score 0.0).
    evolution = getattr(request.app.state, "evolution", None)
    if evolution is not None and _reject_corr_id:
        await evolution.record_feedback_by_correlation(_reject_corr_id, 0.0)

    review_history = getattr(request.app.state, "review_history", None)
    if review_history:
        await review_history.record("relationship", "relationship-evolution", "rejected",
                                    reason=reason)

    return {"status": "rejected"}
