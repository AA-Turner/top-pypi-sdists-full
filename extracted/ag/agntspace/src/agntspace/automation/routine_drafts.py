"""Routine drafts — teach-by-chat (bots A3 pass 3, 2026-09-02).

An agent thread's guided exchange ends in a DRAFT, not a schedule: the agent
calls ``draft_automation``, the draft lands here (one JSON file per draft
under ``agntspace/system/routines/drafts/``, the same vault-root convention
as capability proposals), and the chat renders a card with Try it · Edit ·
Save as routine · Discard. Saving goes through the ``bot-routine`` blueprint
like every other routine; the fields the user changed between the agent's
draft and the saved routine are the training data (Rule 27) — ``agent_draft``
keeps the agent's original so the diff is computable at save time.
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)

EDITABLE_FIELDS = ("name", "task", "schedule", "deliver_to", "notify", "steps")
_DIFF_FIELDS = ("name", "task", "schedule", "deliver_to", "notify")  # arch:deterministic — the draft's user-editable scalar fields


def drafts_dir(vault_dir: Path) -> Path:
    """``<vault>/agntspace/system/routines/drafts`` — ``vault_dir`` is the vault
    ROOT, matching ``capability_proposals.pending_dir``."""
    return Path(vault_dir) / "agntspace" / "system" / "routines" / "drafts"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def diff_draft(agent_draft: dict[str, Any], final: dict[str, Any]) -> list[dict[str, str]]:
    """Fields the user changed between what the agent proposed and what was
    saved — ``[{field, before, after}]``; an unchanged field is not a
    correction and an untouched blank is not a decision (Rule 27c)."""
    out: list[dict[str, str]] = []
    for field in _DIFF_FIELDS:
        before = str((agent_draft or {}).get(field) or "").strip()
        after = str((final or {}).get(field) or "").strip()
        if before != after:
            out.append({"field": field, "before": before, "after": after})
    return out


class RoutineDraftStore:
    def __init__(self, vault_dir: Path) -> None:
        self._dir = drafts_dir(vault_dir)

    def _path(self, draft_id: str) -> Path:
        safe = "".join(ch for ch in draft_id if ch.isalnum() or ch in "-_")
        return self._dir / f"{safe}.json"

    def create(
        self,
        *,
        agent_key: str,
        name: str,
        task: str,
        schedule: str = "",
        deliver_to: str = "observations",
        steps: list[str] | None = None,
        conversation_id: str = "",
        proposed_by: str = "agent",
        notify: str = "",
    ) -> dict[str, Any]:
        draft_id = uuid.uuid4().hex[:12]
        now = _now()
        fields = {
            "name": (name or "").strip(),
            "task": (task or "").strip(),
            "schedule": (schedule or "").strip(),
            "deliver_to": (deliver_to or "observations").strip() or "observations",
            # always | on_finding; blank = the routine-notify default at save time.
            "notify": (notify or "").strip(),
        }
        draft = {
            "id": draft_id,
            "status": "draft",
            "agent_key": (agent_key or "").strip(),
            **fields,
            "steps": [str(s).strip() for s in (steps or []) if str(s).strip()],
            "conversation_id": conversation_id or "",
            "proposed_by": proposed_by,
            "created_at": now,
            "updated_at": now,
            # The agent's ORIGINAL proposal — what the user changes against it
            # at save time is the correction the learner reads (Rule 27a).
            "agent_draft": dict(fields),
        }
        self._write(draft)
        return draft

    def get(self, draft_id: str) -> dict[str, Any] | None:
        path = self._path(draft_id)
        if not path.is_file():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else None
        except (OSError, ValueError):
            log.debug("routine draft unreadable: %s", path, exc_info=True)
            return None

    def list(self) -> list[dict[str, Any]]:
        if not self._dir.is_dir():
            return []
        out: list[dict[str, Any]] = []
        for path in self._dir.glob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if isinstance(data, dict) and data.get("id"):
                out.append(data)
        out.sort(key=lambda d: str(d.get("created_at") or ""), reverse=True)
        return out

    def update(self, draft_id: str, **fields: Any) -> dict[str, Any] | None:
        draft = self.get(draft_id)
        if draft is None:
            return None
        for key, value in fields.items():
            if key not in EDITABLE_FIELDS or value is None:
                continue
            if key == "steps":
                draft["steps"] = [str(s).strip() for s in (value or []) if str(s).strip()]
            else:
                draft[key] = str(value).strip()
        draft["updated_at"] = _now()
        self._write(draft)
        return draft

    def delete(self, draft_id: str) -> bool:
        path = self._path(draft_id)
        if not path.is_file():
            return False
        try:
            path.unlink()
        except OSError:
            return False
        return True

    def _write(self, draft: dict[str, Any]) -> None:
        self._dir.mkdir(parents=True, exist_ok=True)
        target = self._path(draft["id"])
        tmp = target.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(draft, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(target)
