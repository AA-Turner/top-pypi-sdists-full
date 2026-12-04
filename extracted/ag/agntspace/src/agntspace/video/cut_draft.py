"""The first cut (VID1-02 spec section 3).

When ingest completes, a ``video_cut_draft`` job drafts the first cut by
itself, in two parts:

1. **Dead air, by rule** (engine, no model call): word gaps longer than the
   YAML threshold that the silence map confirms become ``dead_air`` cuts that
   leave the YAML pause; the silence before the first word and after the last
   is trimmed to the lead-in and tail.
2. **Retakes, false starts and filler** (agent): ``Agent.invoke_skill
   ("video-cut")`` with the Video Producer. The agent reads the transcript and
   the edit through its tools and proposes cuts through
   ``propose_video_cuts``, which validates every one and applies the accepted
   ones as ONE revision.

A run counts as done only when the agent CALLED ``propose_video_cuts`` (an
empty list is a valid answer: a clean recording has nothing to remove). A run
that only read the transcript raised no error and wrote nothing, which is the
silent success Rule 17 forbids, so it fails and the work queue retries it.

Neither part ever undoes the person: a gap they restored is not cut again,
and the agent cannot cut words they restored (spec 3, "Re-draft").
"""

from __future__ import annotations

import logging
from typing import Any

from agntspace.video.cut_learning import correction_examples, normalize_word, suppressed_fillers
from agntspace.video.edit_config import load_filler_hints
from agntspace.video.edit_list import NoTranscript
from agntspace.video.edit_store import EditConflict

log = logging.getLogger(__name__)

__all__ = ["AGENT_REASONS", "CutDraftService", "DraftNotProposed", "dead_air_ops"]

# arch:deterministic — the reasons the AGENT may give; dead_air is the engine's and user the person's.
AGENT_REASONS = ("retake", "false_start", "filler")
_PROPOSED_PHASE = "proposed"


class DraftNotProposed(RuntimeError):
    """The agent finished without calling ``propose_video_cuts``."""


def _covered(existing: list[dict[str, Any]], a: int, b: int) -> bool:
    return any(c["after_word"] <= a and c["before_word"] >= b for c in existing)


def _silent_ms(silences: list[dict[str, int]], start: int, end: int) -> int:
    return sum(max(0, min(end, s["end_ms"]) - max(start, s["start_ms"])) for s in silences)


def dead_air_ops(words: list[dict[str, Any]], silences: list[dict[str, int]], duration_ms: int,
                 cfg: dict[str, Any], existing: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Cut ops for the dead air the YAML describes. A gap counts when it is
    longer than the threshold AND the silence map confirms at least that much
    silence inside it (a pause filled with music or noise is not dead air).
    Gaps any existing cut already covers, applied OR restored, are skipped."""
    rule = cfg.get("dead_air") or {}
    threshold = int(rule.get("threshold_ms", 700))
    keep = int(rule.get("keep_ms", 250))
    lead_in = int(rule.get("lead_in_ms", 300))
    tail_out = int(rule.get("tail_out_ms", 500))
    n = len(words)
    ops: list[dict[str, Any]] = []
    if not n:
        return ops
    first_start = int(words[0]["start_ms"])
    if first_start > lead_in + threshold and not _covered(existing, -1, 0):
        ops.append({"op": "cut", "after_word": -1, "before_word": 0, "reason": "dead_air", "keep_ms": lead_in,
                    "detail": f"{first_start / 1000:.1f} s before the first word"})
    for a in range(n - 1):
        start, end = int(words[a]["end_ms"]), int(words[a + 1]["start_ms"])
        gap = end - start
        if gap <= threshold or _covered(existing, a, a + 1):
            continue
        if silences and _silent_ms(silences, start, end) < threshold:
            continue
        ops.append({"op": "cut", "after_word": a, "before_word": a + 1, "reason": "dead_air", "keep_ms": keep,
                    "detail": f"{gap / 1000:.1f} s pause"})
    last_end = int(words[-1]["end_ms"])
    if duration_ms - last_end > tail_out + threshold and not _covered(existing, n - 1, n):
        ops.append({"op": "cut", "after_word": n - 1, "before_word": n, "reason": "dead_air", "keep_ms": tail_out,
                    "detail": f"{(duration_ms - last_end) / 1000:.1f} s after the last word"})
    return ops


class CutDraftService:
    """The ``video_cut_draft`` job and the agent tool's validation."""

    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store
        self.edit = svc.edit_list

    def _style_rules(self) -> list[dict[str, Any]]:
        from agntspace.video.style_rules import active_rules

        return active_rules(getattr(self.edit, "_vault_root", None))

    # ── request ───────────────────────────────────────────────────────

    async def request(self, pid: str) -> dict[str, Any]:
        """Queue a draft (or return the one already queued or running).
        Raises :class:`NoTranscript` before a transcript exists."""
        if await self.store.transcript_summary(pid) is None:
            raise NoTranscript(pid)
        active = await self.store.active_job(pid, kind="cut_draft")
        if active is not None:
            return active
        job = await self.store.create_job(pid, kind="cut_draft")
        queue = getattr(self.svc, "_work_queue", None)
        if queue is not None:
            wq_id = await queue.enqueue("video_cut_draft", {"job_id": job["id"]}, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return await self.store.get_job(job["id"])  # type: ignore[return-value]

    # ── the job ───────────────────────────────────────────────────────

    async def run(self, job_id: str, *, agent: Any) -> dict[str, Any]:
        """The work-queue handler body. Raises on an agent failure or a run
        that proposed nothing, so the queue retries with its backoff; the
        dead-air revision is already in place by then (spec 3.2, Failure)."""
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        pid = job["video_project_id"]
        if job["cancel_requested"]:
            await self.store.update_job(job_id, status="cancelled")
            return {"ok": True, "status": "cancelled"}
        await self.store.update_job(job_id, status="running", phase="dead_air", progress=0.1,
                                    error_reason=None, error_detail=None)
        dead = await self._apply_dead_air(pid)
        await self.store.update_job(job_id, phase="agent", progress=0.3)
        if agent is None:
            await self._fail(job_id, "No agent is available in this process to draft the cut.")
            raise DraftNotProposed("no agent available")
        cfg = self.edit.config()
        draft = cfg.get("draft") or {}
        state = await self.edit.state(pid)
        language = state["language"] or "und"
        args = {
            "project": pid,
            "language": language,
            "word_count": state["word_count"],
            "head_revision": state["head_revision"],
            "window_words": int(draft.get("window_words", 1200)),
            "window_overlap_words": int(draft.get("window_overlap_words", 60)),
            "filler_hints": load_filler_hints(getattr(self.svc, "_skills", None), language),
            "do_not_cut_as_filler": sorted(await suppressed_fillers(self.store, language)),
            "correction_examples": await correction_examples(self.store, language,
                                                             int(draft.get("max_correction_examples", 12))),
            # VID1-05: rules the person made the default.
            "style_rules": [{"kind": r["kind"], "text": r.get("text", "")} for r in self._style_rules()
                            if r["kind"] == "keep_reason"],
        }
        try:
            await agent.invoke_skill("video-cut", args, agent_name="video-producer", caller="video_cut_draft")
        except Exception as exc:
            await self._fail(job_id, f"The agent could not draft the cut: {type(exc).__name__}: {exc}"[:2000])
            raise
        after = await self.store.get_job(job_id)
        if not after or after.get("phase") != _PROPOSED_PHASE:
            await self._fail(job_id, "The agent finished without proposing cuts (it never called propose_video_cuts).")
            raise DraftNotProposed(job_id)
        await self.store.update_job(job_id, status="completed", progress=1.0, error_reason=None, error_detail=None)
        self.svc._emit("system", "video_cut_draft_applied", "The first cut of a recording was drafted",
                       {"project": pid, "dead_air_cuts": dead})
        return {"ok": True, "status": "completed", "dead_air_cuts": dead}

    async def _fail(self, job_id: str, detail: str) -> None:
        await self.store.update_job(job_id, status="failed", error_reason="video_cut_draft_failed", error_detail=detail)

    async def _apply_dead_air(self, pid: str) -> int:
        """The engine's revision. Re-reads the head and retries once when the
        person edited in between (word anchors make the ops still valid)."""
        for _attempt in range(2):
            state = await self.edit.state(pid)
            words = await self.store.all_words(pid)
            silences = await self.store.silences(pid)
            ops = dead_air_ops(words, silences, state["original_ms"], self.edit.config(), state["document"]["cuts"])
            if not ops:
                return 0
            try:
                await self.edit.apply(pid, base_revision=state["head_revision"], ops=ops, author="engine",
                                      summary=f"Dead air: {len(ops)} pause(s) shortened")
                return len(ops)
            except EditConflict:
                continue
        return 0

    # ── the agent tool ────────────────────────────────────────────────

    async def propose(self, pid: str, *, base_revision: int | None, cuts: list[Any],
                      agent_key: str | None = "video-producer") -> dict[str, Any]:
        """Validate the agent's cuts and apply the accepted ones as one
        revision. Every refusal carries a reason (Rule 16: the agent may only
        report what this returns as applied)."""
        state = await self.edit.state(pid)
        words = await self.store.all_words(pid)
        n = len(words)
        suppressed = await suppressed_fillers(self.store, state["language"] or "und")
        from agntspace.video.style_rules import forbidden

        kept_reasons = forbidden(self._style_rules())["cut_reason"]
        restored = [c for c in state["document"]["cuts"] if c["status"] == "restored"]
        restored_words = {i for c in restored for i in range(c["after_word"] + 1, c["before_word"])}
        accepted: list[dict[str, Any]] = []
        refused: list[dict[str, Any]] = []
        for raw in cuts if isinstance(cuts, list) else []:
            cut = raw if isinstance(raw, dict) else {}
            a, b = cut.get("after_word"), cut.get("before_word")
            reason, detail = cut.get("reason"), str(cut.get("detail") or "").strip()
            why = None
            if not isinstance(a, int) or not isinstance(b, int) or isinstance(a, bool) or isinstance(b, bool):
                why = ("bad_anchor", "after_word and before_word must be whole numbers")
            elif not (-1 <= a < b <= n):
                why = ("bad_anchor", f"needs -1 <= after_word < before_word <= {n}")
            elif reason not in AGENT_REASONS:
                why = ("bad_reason", f"reason must be one of {', '.join(AGENT_REASONS)}")
            elif not detail:
                why = ("no_detail", "every cut needs a one-line reason the person will read")
            elif reason in kept_reasons:
                why = ("style_rule", "a style rule the person approved says not to cut for this reason")
            else:
                removed = list(range(a + 1, b))
                if any(i in restored_words for i in removed):
                    why = ("restored_by_person", "the person restored these words; they stay")
                elif reason == "filler" and removed and all(
                        normalize_word(words[i]["text"]) in suppressed for i in removed):
                    why = ("suppressed_filler", "the person kept this word when it was cut as filler before")
            if why:
                refused.append({"cut": cut, "reason": why[0], "detail": why[1]})
                continue
            accepted.append({"op": "cut", "after_word": a, "before_word": b, "reason": reason, "detail": detail[:300]})
        head = state["head_revision"]
        if accepted:
            try:
                out = await self.edit.apply(pid, base_revision=base_revision, ops=accepted, author="agent",
                                            agent_key=agent_key, summary=f"Agent draft: {len(accepted)} cut(s)")
            except EditConflict as exc:
                return {"ok": False, "reason": "video_edit_conflict", "head_revision": exc.head,
                        "detail": "The edit changed meanwhile; read it again with get_video_edit and propose on the new head.",
                        "applied": [], "refused": refused}
            head = out["head_revision"]
        await self._mark_proposed(pid)
        return {"ok": True, "head_revision": head, "applied": accepted, "refused": refused,
                "applied_count": len(accepted), "refused_count": len(refused)}

    async def _mark_proposed(self, pid: str) -> None:
        job = await self.store.active_job(pid, kind="cut_draft")
        if job is not None:
            await self.store.update_job(job["id"], phase=_PROPOSED_PHASE, progress=0.9)


async def request_draft_after_ingest(svc: Any, pid: str) -> dict[str, Any] | None:
    """Queue the first cut once a transcript exists, unless the head edit
    already belongs to this transcript (a person's edit is never redrafted
    behind their back)."""
    try:
        summary = await svc.store.transcript_summary(pid)
        head = await svc.store.head_revision(pid)
        if summary is None or (head and head["document"].get("transcript_id") == summary["id"]):
            return None
        return await CutDraftService(svc).request(pid)
    except Exception:  # noqa: BLE001 - ingest is done; a draft that cannot be queued is offered as Re-draft
        log.warning("could not queue the first cut for %s", pid, exc_info=True)
        return None
