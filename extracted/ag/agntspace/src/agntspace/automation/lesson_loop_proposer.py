"""Proposals that close the CI lesson loop (Rule 21).

Two things the Agent runs page already measures and, until now, only showed:

* a CI failure that came back and that no lesson names (kind ``lesson-gap``):
  the card carries a drafted lesson with the facts filled in, so writing the
  lesson is finishing a draft and not starting from a blank page;
* a lesson class that was recorded again after its guard shipped (kind
  ``guard-not-held``): the guard does not catch what it was written for.

The evidence lives in the web process (``CiSource`` reads GitHub there), so
this is not a heartbeat detector: ``CiSource`` calls ``consider`` after each
read of a repository's failures or lessons, and the cadence gate is here.

Approve is an acknowledgement for both kinds. Nothing here writes into a
repository: the lesson file belongs to the repository's developers.

A ``lesson-gap`` card has a third answer, ``expected``: the failure is a check
doing its job (a merge gate that blocks until someone acts outside the code,
such as applying a migration), not a mistake. That decision holds when the
failure happens again; every other decision is undone by new evidence.

Decisions are remembered per finding with the evidence it had (the failure's
last run, the class's recurrence count). A decided finding returns only when
that evidence moves: the failure happens again, or the class is recorded once
more. A finding that stops being true (a lesson now names the failure, the
failure left the window) retracts its own card.

Strategy (cadence, flood caps, the draft's wording) is in
``defaults/skills/_meta/lesson-loop/config/proposals.yaml``.
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from agntspace.automation.capability_proposals import (
    get_proposal,
    list_pending,
    pending_dir,
    reject_proposal,
    stable_proposal_id,
    write_proposal,
)

log = logging.getLogger(__name__)

KIND_GAP = "lesson-gap"
KIND_GUARD = "guard-not-held"
_KINDS = (KIND_GAP, KIND_GUARD)
DECISIONS = ("acknowledged", "dismissed")
EXPECTED = "expected"  # a lesson-gap only: the check works as meant; kept when the failure happens again
DEFAULT_LESSONS_AT = "tasks/lessons.md"  # where a new lesson goes when the repository's layout is not known


@dataclass(frozen=True)
class _LessonsHome:
    """Where a repository's next lesson goes, as the lesson-gap card links to it."""

    path: str
    kept: bool = True
    default_branch: str = ""

    def payload(self) -> dict[str, str]:
        """The card's link values: ``lessons_at`` opens a lessons file or folder that exists; ``lessons_start``
        with ``default_branch`` starts one. A repository with no lessons never gets ``lessons_at``, so the
        card cannot link to a file that is not there."""
        if self.kept:
            return {"lessons_at": self.path, "lessons_start": "", "default_branch": ""}
        return {"lessons_at": "", "lessons_start": self.path, "default_branch": self.default_branch}


def _decisions_file(vault_dir: Path) -> Path:
    return vault_dir / "agntspace" / "system" / "lesson-loop" / "decisions.json"


def load_decisions(vault_dir: Path) -> dict[str, dict[str, Any]]:
    try:
        data = json.loads(_decisions_file(vault_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _save_decisions(vault_dir: Path, decisions: dict[str, dict[str, Any]]) -> bool:
    path = _decisions_file(vault_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(decisions, indent=1, sort_keys=True), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        log.warning("lesson-loop: decisions not saved", exc_info=True)
        return False
    return True


def draft_path(vault_dir: Path, proposal_id: str) -> Path:
    """The drafted lesson of a ``lesson-gap`` proposal, beside its JSON."""
    return pending_dir(vault_dir, KIND_GAP) / f"{proposal_id}.md"


def draft_logical_path(proposal_id: str) -> str:
    return f"memory/pending/{KIND_GAP}-proposals/{proposal_id}.md"


class _Blank(dict):
    def __missing__(self, key: str) -> str:
        return ""


def render_draft(template: str, item: dict, repo: str, day: str) -> str:
    """The lesson draft for one failure: the facts are filled in, the judgement is left to the writer.

    Only what was measured goes in (Rule 16). What caused it and how to prevent it are prompts in
    the template, never guesses.
    """
    from agntspace.vault.reader import dump_frontmatter_block

    error = (item.get("error") or "").strip()
    step = (item.get("step") or "").strip()
    job = str(item.get("job") or "")
    what = error or (f"step \"{step}\"" if step else job)
    branches = ", ".join(f"{name} ({n})" for name, n in item.get("branches") or [])
    values = _Blank(
        date=day, repo=repo, workflow=str(item.get("workflow") or ""), job=job,
        jobs=", ".join(item.get("job_names") or [job]), step=step or "(not read)",
        error=error or "(GitHub attached no error line, and the job log named none)",
        what=what, runs=item.get("runs", 0), days=item.get("days", 0),
        first=str(item.get("first") or "")[:10], last=str(item.get("last") or "")[:10],
        branches=branches or "(none read)", url=str(item.get("url") or ""),
        where="a local check, before the push" if item.get("local") else "GitHub Actions",
    )
    body = template.format_map(values).strip() + "\n"
    return dump_frontmatter_block({"author": "agent", "agent": "lesson-loop", "date": day, "type": "lesson-draft"}) + "\n" + body


class LessonLoopProposer:
    """Writes and retracts ``lesson-gap`` and ``guard-not-held`` proposals for watched repositories."""

    def __init__(self, vault_dir: Path, *, config: dict | None = None, today: Callable[[], date] | None = None) -> None:
        self._today = today or (lambda: datetime.now(UTC).date())
        self._vault_dir = Path(vault_dir)
        self._cfg = config or {}
        self._activity: Any = None
        self._last: dict[str, float] = {}

    # config ---------------------------------------------------------------

    @property
    def enabled(self) -> bool:
        return bool(self._cfg.get("enabled", True))

    @property
    def cadence_hours(self) -> float:
        return float(self._cfg.get("cadence_hours", 6))

    @property
    def min_runs(self) -> int:
        return int(self._cfg.get("min_runs", 2))

    @property
    def max_gap_proposals(self) -> int:
        return int(self._cfg.get("max_gap_proposals", 5))

    @property
    def max_guard_proposals(self) -> int:
        return int(self._cfg.get("max_guard_proposals", 5))

    @property
    def guard_window_days(self) -> int:
        return int(self._cfg.get("guard_window_days", 30))

    @property
    def draft_template(self) -> str:
        return str(self._cfg.get("draft_template") or "")

    # entry point ------------------------------------------------------------

    async def consider(self, repo: str, items: list[dict], classes: list[dict], *, force: bool = False,
                       lessons_at: str = "", lessons_kept: bool = True, default_branch: str = "") -> dict[str, Any]:
        """Propose what this repository's failures and lessons show is missing. Never raises.

        ``lessons_at``: where this repository keeps its lessons (``tasks/lessons.md`` or ``docs/lessons``),
        for the card's link to the place the drafted lesson goes. ``lessons_kept`` False: the repository
        keeps no lessons yet, so the link starts ``lessons_at`` on ``default_branch`` instead of opening it.
        """
        if not self.enabled:
            return {"ran": False, "reason": "disabled"}
        now = time.monotonic()
        if not force and now - self._last.get(repo, float("-inf")) < self.cadence_hours * 3600:
            return {"ran": False, "reason": "cadence"}
        self._last[repo] = now
        try:
            home = _LessonsHome(lessons_at or DEFAULT_LESSONS_AT, lessons_kept, default_branch)
            return await asyncio.to_thread(self._consider, repo, items, classes, home)
        except Exception:  # noqa: BLE001
            log.warning("lesson-loop: proposing failed for %s", repo, exc_info=True)
            return {"ran": False, "reason": "error"}

    def _consider(self, repo: str, items: list[dict], classes: list[dict], home: _LessonsHome | None = None) -> dict[str, Any]:
        home = home or _LessonsHome(DEFAULT_LESSONS_AT)
        decisions = load_decisions(self._vault_dir)
        today = self._today()
        day = today.isoformat()

        # A failure that came back, whose cause is read, and that no lesson names.
        gaps = [
            it for it in items
            if not it.get("recorded") and not it.get("unread") and int(it.get("runs") or 0) >= self.min_runs
        ]
        gaps.sort(key=lambda it: (int(it.get("runs") or 0), str(it.get("last") or "")), reverse=True)
        # A guard that failed long ago is history, not news: only a class recorded again recently is reported.
        recent = (today - timedelta(days=self.guard_window_days)).isoformat()
        broken = [c for c in classes if c.get("status") == "broken" and str(c.get("last") or "") >= recent]
        broken.sort(key=lambda c: (str(c.get("last") or ""), int(c.get("after_guard") or 0)), reverse=True)

        # The caps bound the cards OPEN for this repository, not the cards written per pass: a pass runs
        # several times a day, and five more cards each time is a flood by the evening.
        open_now = {
            kind: {p.target for p in list_pending(self._vault_dir, kind) if str((p.payload or {}).get("repo") or "") == repo}
            for kind in _KINDS
        }
        written = {KIND_GAP: 0, KIND_GUARD: 0}
        decided = {KIND_GAP: 0, KIND_GUARD: 0}
        live: dict[str, set[str]] = {
            KIND_GAP: {f"{repo}:{it['key']}" for it in gaps},
            KIND_GUARD: {f"{repo}:{c['name']}" for c in broken},
        }
        # First, a card whose finding is no longer true retracts itself: the lesson was written, the
        # failure left the window (or its cause was read and it groups differently now), the class is
        # quiet again. Only this repository's cards are judged. Retracting first frees room under the caps.
        retracted = 0
        for kind in _KINDS:
            for p in list_pending(self._vault_dir, kind):
                if str((p.payload or {}).get("repo") or "") != repo or p.target in live[kind]:
                    continue
                self._remove(kind, p.proposal_id)
                open_now[kind].discard(p.target)
                retracted += 1

        for it in gaps:
            target = f"{repo}:{it['key']}"
            mark = str(it.get("last") or "")
            live[KIND_GAP].add(target)
            decision = decisions.get(f"{KIND_GAP}:{target}") or {}
            if decision.get("decision") == EXPECTED or decision.get("mark") == mark:
                decided[KIND_GAP] += 1
                continue
            if target not in open_now[KIND_GAP] and len(open_now[KIND_GAP]) >= self.max_gap_proposals:
                continue
            if self._write_gap(repo, it, target, mark, day, home):
                written[KIND_GAP] += 1
            open_now[KIND_GAP].add(target)

        for c in broken:
            target = f"{repo}:{c['name']}"
            mark = str(c.get("after_guard") or 0)
            live[KIND_GUARD].add(target)
            if (decisions.get(f"{KIND_GUARD}:{target}") or {}).get("mark") == mark:
                decided[KIND_GUARD] += 1
                continue
            if target not in open_now[KIND_GUARD] and len(open_now[KIND_GUARD]) >= self.max_guard_proposals:
                continue
            if self._write_guard(repo, c, target, mark):
                written[KIND_GUARD] += 1
            open_now[KIND_GUARD].add(target)

        return {
            "ran": True, "gaps": len(gaps), "guards_not_held": len(broken),
            "gap_proposals": written[KIND_GAP], "guard_proposals": written[KIND_GUARD],
            "already_decided": decided[KIND_GAP] + decided[KIND_GUARD], "retracted": retracted,
            "proposals_written": written[KIND_GAP] + written[KIND_GUARD],
        }

    # writers ----------------------------------------------------------------

    def _write_gap(self, repo: str, it: dict, target: str, mark: str, day: str, home: _LessonsHome | None = None) -> bool:
        home = home or _LessonsHome(DEFAULT_LESSONS_AT)
        pid = stable_proposal_id(KIND_GAP, target)
        existing = get_proposal(self._vault_dir, KIND_GAP, pid)
        runs, days = int(it.get("runs") or 0), int(it.get("days") or 0)
        before = (existing.payload or {}) if existing is not None else {}
        where = home.payload()
        same = existing is not None and (before.get("mark"), before.get("runs")) == (mark, runs) and all(
            before.get(k, "") == v for k, v in where.items())
        if same and draft_path(self._vault_dir, pid).is_file():
            return False  # the same evidence is already on a card
        error = (it.get("error") or "").strip()
        step = (it.get("step") or "").strip()
        what = error or (f"step \"{step}\"" if step else str(it.get("job") or ""))
        try:
            path = draft_path(self._vault_dir, pid)
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".md.tmp")
            tmp.write_text(render_draft(self.draft_template, it, repo, day), encoding="utf-8", newline="\n")
            tmp.replace(path)
        except OSError:
            log.warning("lesson-loop: draft not written for %s", target, exc_info=True)
            return False
        proposal, err = write_proposal(
            self._vault_dir, KIND_GAP, target=target,
            title=f"No lesson for a repeated failure in {repo}: {what[:90]}",
            description=(
                f"{it.get('workflow') or 'A check'} / {it.get('job')} failed the same way in {runs} runs "
                f"on {days} day{'s' if days != 1 else ''} (last {str(it.get('last') or '')[:10]}), and no lesson names it."
            ),
            rationale=(
                "A failure that comes back with no lesson is a mistake the repository has not learned from: "
                "nothing tells the next person or agent what to check first."
            ),
            proposed_by="lesson-loop", examples=[what] if what else [],
            payload={
                "repo": repo, "key": it.get("key"), "mark": mark, "workflow": it.get("workflow"),
                "job": it.get("job"), "step": step, "error": error, "runs": runs, "days": days,
                "first": it.get("first"), "last": it.get("last"), "url": it.get("url"),
                "local": bool(it.get("local")), "preview_path": draft_logical_path(pid),
                # Where the drafted lesson goes in the repository: the card's button opens it, or starts
                # the lessons file when the repository keeps none yet.
                **where,
            },
        )
        if proposal is None:
            log.debug("lesson-loop: gap proposal not written for %s: %s", target, err)
            return False
        self._log("lesson_gap_proposed", f"Proposed a lesson for a failure seen in {runs} runs of {repo}",
                  {"repo": repo, "key": it.get("key"), "runs": runs, "proposal_id": proposal.proposal_id})
        return True

    def _write_guard(self, repo: str, c: dict, target: str, mark: str) -> bool:
        pid = stable_proposal_id(KIND_GUARD, target)
        existing = get_proposal(self._vault_dir, KIND_GUARD, pid)
        if existing is not None and (existing.payload or {}).get("mark") == mark:
            return False
        after = int(c.get("after_guard") or 0)
        proposal, err = write_proposal(
            self._vault_dir, KIND_GUARD, target=target,
            title=f"A guard did not hold in {repo}: {c['name']}",
            description=(
                f"The lesson class \"{c['name']}\" was recorded {after} more time{'s' if after != 1 else ''} "
                f"after its guard shipped on {c.get('guard_since')} (last {c.get('last')}: {c.get('last_title')})."
            ),
            rationale=(
                "A guard exists so the mistake cannot be made again. The mistake was made again, "
                "so the guard does not catch the case it was written for."
            ),
            proposed_by="lesson-loop", examples=[str(c.get("guard") or "")] if c.get("guard") else [],
            payload={
                "repo": repo, "class": c["name"], "mark": mark, "guard": c.get("guard"),
                "guard_since": c.get("guard_since"), "after_guard": after, "entries": c.get("entries"),
                "last": c.get("last"), "last_title": c.get("last_title"), "last_path": c.get("last_path"),
            },
        )
        if proposal is None:
            log.debug("lesson-loop: guard proposal not written for %s: %s", target, err)
            return False
        self._log("guard_not_held_proposed", f"Reported a guard that did not hold in {repo}: {c['name']}",
                  {"repo": repo, "class": c["name"], "after_guard": after, "proposal_id": proposal.proposal_id})
        return True

    def _remove(self, kind: str, proposal_id: str) -> None:
        reject_proposal(self._vault_dir, kind, proposal_id)
        if kind == KIND_GAP:
            draft_path(self._vault_dir, proposal_id).unlink(missing_ok=True)

    def _log(self, action: str, summary: str, details: dict) -> None:
        if self._activity is None:
            return
        try:
            self._activity.log("agent", action, summary, details, importance="medium")
        except Exception:  # noqa: BLE001
            log.debug("lesson-loop: activity log failed", exc_info=True)


def decide_lesson_loop_proposal(vault_dir: Path, kind: str, proposal_id: str, decision: str) -> tuple[bool, str, dict[str, Any]]:
    """Remember the decision with the evidence it was made on, then clear the card.

    ``decision`` is ``acknowledged`` or ``dismissed``, or for a ``lesson-gap`` ``expected``. None
    writes a lesson or repairs a guard: both are work in the repository. An acknowledged or dismissed
    finding returns when its evidence moves; an expected failure does not return when it happens again.
    """
    if kind not in _KINDS:
        return False, "unknown_kind", {}
    if decision not in DECISIONS and not (kind == KIND_GAP and decision == EXPECTED):
        return False, "unknown_decision", {}
    proposal = get_proposal(vault_dir, kind, proposal_id)
    if proposal is None:
        return False, "not_found", {}
    payload = proposal.payload or {}
    decisions = load_decisions(vault_dir)
    decisions[f"{kind}:{proposal.target}"] = {
        "decision": decision, "mark": str(payload.get("mark") or ""),
        "at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "proposal_id": proposal_id,
    }
    if not _save_decisions(vault_dir, decisions):
        return False, "write_failed", {}
    reject_proposal(vault_dir, kind, proposal_id)
    if kind == KIND_GAP:
        draft_path(vault_dir, proposal_id).unlink(missing_ok=True)
    details = {k: payload.get(k) for k in ("repo", "key", "class", "runs", "after_guard", "error", "guard") if payload.get(k) is not None}
    return True, decision, details
