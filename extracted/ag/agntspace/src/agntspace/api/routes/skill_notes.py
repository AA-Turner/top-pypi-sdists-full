"""Per-skill fix backlog and revisions (ARMS plan, Phase 5: ``/note``).

Notes: ``/api/skills/{skill}/notes`` (list, add, dismiss) — SQLite only.
Revisions: ``/api/skill-revisions/{skill}`` (draft one from the open notes),
``…/approve`` (write the skill), ``…/reject`` (notes back to the backlog). The
revision routes write the vault and sit under one prefix the contract maps to
``write_vault``. The engine is ``skills/notes.py``.
"""

from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from agntspace.skills import notes as skill_notes

log = logging.getLogger(__name__)

router = APIRouter(tags=["skills"])


def _store(request: Request) -> skill_notes.SkillNotesStore:
    store = getattr(request.app.state, "skill_notes", None)
    if store is None:
        raise HTTPException(status_code=503, detail={"reason": "skill_notes_unavailable"})
    return store


def _skill(request: Request, name: str):  # noqa: ANN202
    skill = request.app.state.skills.get_skill(name)
    if skill is None:
        raise HTTPException(status_code=404, detail={"reason": "unknown_skill", "skill": name})
    return skill


def _log(request: Request, action: str, summary: str, details: dict, importance: str = "low") -> None:
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    try:
        activity.log(category="skills", action=action, summary=summary, details=details, importance=importance)
        request.state.activity_recorded = True
    except Exception:
        log.debug("skill-notes activity event not recorded", exc_info=True)


def _vault_dir(request: Request) -> Path:
    """``settings.vault_dir`` is the ``agntspace/`` folder: the base the
    VaultWriter joins ``system/...`` onto, so reads use the same base."""
    return Path(request.app.state.settings.vault_dir)


def _revision_files(request: Request, name: str) -> tuple[Path, Path]:
    md, meta = skill_notes.revision_paths(name)
    base = _vault_dir(request)
    return base / md, base / meta


def _pending_revision(request: Request, name: str) -> dict | None:
    _md, meta = _revision_files(request, name)
    if not meta.is_file():
        return None
    try:
        return json.loads(meta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# -- notes -------------------------------------------------------------------------

@router.get("/skills/{skill_name}/notes")
async def list_skill_notes(request: Request, skill_name: str) -> dict:
    """The skill's backlog: open notes, notes in a pending revision, and that revision."""
    _skill(request, skill_name)
    items = await _store(request).list(skill_name)
    pending = await asyncio.to_thread(_pending_revision, request, skill_name)
    return {
        "skill": skill_name,
        "items": items,
        "total": len(items),
        "open": sum(1 for n in items if n["status"] == "open"),
        "revision": {"proposal_id": f"skill_revision:{skill_name}", "notes": len(pending.get("note_ids") or [])}
        if pending else None,
    }


class NoteRequest(BaseModel):
    note: str


@router.post("/skills/{skill_name}/notes")
async def add_skill_note(request: Request, skill_name: str, body: NoteRequest) -> dict:
    """Park a fix on the skill's backlog."""
    _skill(request, skill_name)
    text = body.note.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Write the fix you want in this skill.")
    note = await _store(request).add(skill_name, text, source="user")
    _log(request, "skill_note_added", f"Noted a fix for {skill_name}: {text[:80]}", {"skill": skill_name, "note_id": note["id"]})
    return note


@router.delete("/skills/{skill_name}/notes/{note_id}")
async def dismiss_skill_note(request: Request, skill_name: str, note_id: int) -> dict:
    """Take an open note off the backlog (it stays in the table as dismissed)."""
    store = _store(request)
    note = await store.get(note_id)
    if note is None or note["skill"] != skill_name:
        raise HTTPException(status_code=404, detail={"reason": "unknown_note"})
    if note["status"] != "open":
        raise HTTPException(status_code=409, detail="That note is part of a pending revision; approve or reject it first.")
    await store.set_status([note_id], "dismissed")
    _log(request, "skill_note_dismissed", f"Dismissed a note on {skill_name}", {"skill": skill_name, "note_id": note_id})
    return {"ok": True, "id": note_id, "status": "dismissed"}


# -- revisions -----------------------------------------------------------------------

async def _draft_skill_revision(request: Request, skill_name: str) -> dict:
    """Draft the open notes as a reviewable revision without writing the skill."""
    from agntspace.vault.writer import VaultWriter

    skill = _skill(request, skill_name)
    if await asyncio.to_thread(_pending_revision, request, skill_name):
        raise HTTPException(status_code=409, detail="A revision of this skill is already waiting for review.")
    agent = getattr(request.app.state, "agent", None)
    if agent is None or not hasattr(agent, "draft_skill_revision"):
        raise HTTPException(status_code=503, detail={"reason": "agent_unavailable"})
    store = _store(request)
    notes = [n for n in await store.list(skill_name, statuses=("open",))]
    loader = request.app.state.skills
    current = await asyncio.to_thread((Path(loader.skills_dir) / skill.path).read_text, encoding="utf-8")
    try:
        revised, model = await agent.draft_skill_revision(skill_name, current, notes)
    except skill_notes.RevisionError as exc:
        raise HTTPException(status_code=409, detail={"reason": "revision_failed", "message": exc.reason}) from exc
    md, meta = skill_notes.revision_paths(skill_name)
    writer = VaultWriter(_vault_dir(request))
    await writer.awrite(md, revised, contract_action="write_vault")
    await writer.awrite(meta, skill_notes.revision_meta(skill_name, skill.path, current, notes, model),
                        contract_action="write_vault")
    await store.set_status([n["id"] for n in notes], "proposed")
    _log(request, "skill_revision_drafted", f"Drafted a revision of {skill_name} from {len(notes)} notes",
         {"skill": skill_name, "notes": len(notes), "model": model}, importance="medium")
    return {"ok": True, "skill": skill_name, "proposal_id": f"skill_revision:{skill_name}", "notes": len(notes)}


async def queue_skill_tuning(
    request: Request,
    skill_name: str,
    note: str,
    *,
    source: str,
    source_ref: str,
) -> dict:
    """Turn a concrete external finding into the normal reviewed revision path.

    This deliberately refuses to merge findings into an already drafted
    revision: its metadata and displayed diff are immutable review evidence.
    The action-plan item therefore remains pending until the existing review is
    decided, then a retry safely reuses the same note via ``source_ref``.
    """
    _skill(request, skill_name)
    if await asyncio.to_thread(_pending_revision, request, skill_name):
        raise HTTPException(
            status_code=409,
            detail="A revision of this skill is already waiting for review. Decide it before tuning the skill again.",
        )
    await _store(request).add_once(
        skill_name,
        note,
        source=source,
        conversation_id=source_ref,
    )
    return await _draft_skill_revision(request, skill_name)


@router.post("/skill-revisions/{skill_name}")
async def draft_skill_revision(request: Request, skill_name: str) -> dict:
    """Apply all: draft one revised SKILL.md from the skill's open notes and file
    it as a ``skill_revision`` proposal. Nothing is written to the skill."""
    return await _draft_skill_revision(request, skill_name)


class RevisionDecision(BaseModel):
    content: str | None = None
    reason: str | None = None


@router.post("/skill-revisions/{skill_name}/approve")
async def approve_skill_revision(request: Request, skill_name: str, body: RevisionDecision | None = None) -> dict:
    """Write the revised SKILL.md (as reviewed, edits included) and mark its notes applied."""
    from agntspace.vault.writer import VaultWriter

    skill = _skill(request, skill_name)
    meta = await asyncio.to_thread(_pending_revision, request, skill_name)
    if meta is None:
        raise HTTPException(status_code=404, detail="That revision is no longer pending. Refresh to see what is left.")
    md_path, meta_path = _revision_files(request, skill_name)
    loader = request.app.state.skills
    current = await asyncio.to_thread((Path(loader.skills_dir) / skill.path).read_text, encoding="utf-8")
    if skill_notes.content_hash(current) != meta.get("base_hash"):
        raise HTTPException(
            status_code=409,
            detail="The skill changed after this revision was drafted. Reject it and draft a new one from the notes.",
        )
    drafted = await asyncio.to_thread(md_path.read_text, encoding="utf-8")
    content = (body.content if body and body.content else None) or drafted
    if skill_notes.frontmatter_name(content) != skill_name and not content.lstrip().startswith("---"):
        # The proposal viewer shows and edits the body only; the frontmatter
        # is the drafted revision's.
        content = skill_notes.with_frontmatter_of(drafted, content)
    if skill_notes.frontmatter_name(content) != skill_name:
        raise HTTPException(status_code=400, detail="The revision must keep the skill's frontmatter and its name.")
    await VaultWriter(_vault_dir(request)).awrite(f"system/skills/{skill.path}", content, contract_action="write_vault")
    await asyncio.to_thread(loader.load_all)
    ids = [int(i) for i in meta.get("note_ids") or []]
    await _store(request).set_status(ids, "applied")
    for p in (md_path, meta_path):
        p.unlink(missing_ok=True)
    _log(request, "skill_revision_applied", f"Applied {len(ids)} notes to {skill_name}",
         {"skill": skill_name, "note_ids": ids}, importance="medium")
    return {"ok": True, "skill": skill_name, "applied": len(ids)}


@router.post("/skill-revisions/{skill_name}/reject")
async def reject_skill_revision(request: Request, skill_name: str, body: RevisionDecision | None = None) -> dict:
    """Discard the drafted revision; its notes go back on the backlog."""
    meta = await asyncio.to_thread(_pending_revision, request, skill_name)
    if meta is None:
        raise HTTPException(status_code=404, detail="That revision is no longer pending. Refresh to see what is left.")
    ids = [int(i) for i in meta.get("note_ids") or []]
    await _store(request).set_status(ids, "open")
    for p in _revision_files(request, skill_name):
        p.unlink(missing_ok=True)
    reason = (body.reason if body else None) or ""
    _log(request, "skill_revision_rejected", f"Rejected the drafted revision of {skill_name}",
         {"skill": skill_name, "note_ids": ids, "reason": reason}, importance="medium")
    return {"ok": True, "skill": skill_name, "reopened": len(ids)}
