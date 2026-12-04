"""The visuals draft (VID1-03 spec section 5).

**Suggest visuals** (the Visuals tab, ``video-edit suggest-visuals`` or the
agent) queues a ``video_visuals_draft`` job. Its handler calls
``Agent.invoke_skill("video-visuals", ...)`` on the Video Producer (Rule 17
Tier A) with the edit's size, the template catalogue, the craft rules from
YAML, the brand kit's tone and the person's corrections. The agent reads the
words through ``get_video_transcript`` / ``get_video_edit`` and proposes
overlays through ``propose_video_overlays``, which validates every one and
applies the accepted ones as ONE revision by ``agent``.

A run counts as done only when the agent CALLED ``propose_video_overlays``
(an empty list is a valid answer: a talk with nothing worth showing). A run
that only read the transcript fails, and the work queue retries it.

The validation is where the person's word holds even when the model forgets
it: a template-and-text pair they removed is refused, words where they said
"no visual" are refused, and the per-minute budget and the wild-card share
come from YAML, not from the prompt.
"""

from __future__ import annotations

import logging
import math
from typing import Any

from agntspace.video import brand_kit, composition, facts
from agntspace.video.edit_list import NoTranscript
from agntspace.video.edit_store import EditConflict
from agntspace.video.edit_times import Span
from agntspace.video.overlay_times import overlay_windows
from agntspace.video.templates import TemplateParamError, catalogue, validate_params
from agntspace.video.visual_learning import (
    correction_examples,
    effect_examples,
    overlay_text,
    pair_key,
    refused_effect_ranges,
    refused_ranges,
    suppressed_pairs,
)

log = logging.getLogger(__name__)

__all__ = ["VisualsDraftService", "VisualsNotProposed"]

_PROPOSED_PHASE = "proposed"
_KIND = "visuals_draft"


class VisualsNotProposed(RuntimeError):
    """The agent finished without calling ``propose_video_overlays``."""


def _int(value: Any) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


class VisualsDraftService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store
        self.edit = svc.edit_list

    def _cfg(self) -> dict[str, Any]:
        return self.edit.config().get("visuals") or {}

    # ── request ───────────────────────────────────────────────────────

    async def request(self, pid: str) -> dict[str, Any]:
        """Queue a draft (or return the one already queued or running).
        Raises :class:`NoTranscript` before a transcript exists."""
        if await self.store.transcript_summary(pid) is None:
            raise NoTranscript(pid)
        active = await self.store.active_job(pid, kind=_KIND)
        if active is not None:
            return active
        job = await self.store.create_job(pid, kind=_KIND)
        queue = getattr(self.svc, "_work_queue", None)
        if queue is not None:
            wq_id = await queue.enqueue("video_visuals_draft", {"job_id": job["id"]}, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return await self.store.get_job(job["id"])  # type: ignore[return-value]

    async def latest(self, pid: str) -> dict[str, Any] | None:
        return await self.store.latest_job(pid, kind=_KIND)

    # ── what the agent is given ───────────────────────────────────────

    async def skill_args(self, pid: str) -> dict[str, Any]:
        cfg = self._cfg()
        state = await self.edit.state(pid)
        language = state["language"] or "und"
        kit = brand_kit.load(getattr(self.edit, "_vault_root", None))
        templates = self.edit.templates()
        return {
            "project": pid,
            "language": language,
            "word_count": state["word_count"],
            "head_revision": state["head_revision"],
            "edited_ms": state["edited_ms"],
            "window_words": int(cfg.get("window_words", 1200)),
            "max_overlays": self._budget(state["edited_ms"]),
            "wild_card_share": float(cfg.get("wild_card_share", 0.2)),
            "templates": catalogue(templates),
            "tone": kit.get("tone") or "",
            "existing_overlays": [
                {"id": o["id"], "template": o["template"], "text": overlay_text(o.get("params"), templates.get(o["template"])),
                 "start_word": o["start_word"], "end_word": o["end_word"], "state": o["state"], "author": o["author"]}
                for o in state["overlays"]],
            "no_visual_here": [{"start_word": a, "end_word": b} for a, b in await refused_ranges(self.store, pid)],
            "do_not_repeat": [{"template": t, "text": x} for t, x in sorted(await suppressed_pairs(self.store, language))],
            "correction_examples": await correction_examples(self.store, language,
                                                             int(cfg.get("max_correction_examples", 12))),
            # VID1-16: footage effects and layouts.
            "effect_types": {name: (spec or {}).get("params") or {}
                             for name, spec in (self.edit.effect_rules().get("types") or {}).items()},
            "max_effects": self._effect_budget(state["edited_ms"]),
            "existing_effects": [
                {"id": e["id"], "type": e["type"], "region": e["region"], "start_word": e["start_word"],
                 "end_word": e["end_word"], "state": e["state"], "author": e["author"]} for e in state["effects"]],
            "no_effect_here": [{"type": t, "start_word": a, "end_word": b}
                               for t, a, b in await refused_effect_ranges(self.store, pid)],
            "effect_examples": await effect_examples(self.store, language, int(cfg.get("max_correction_examples", 12))),
            # VID1-05: work the person kept in other projects, for similar
            # passages, and the style rules they made the default.
            "approved_examples": await self._approved_examples(pid, language),
            # VID1-13: a recording made from the script has no camera; its
            # visuals are full-screen scenes, one per script beat.
            **(await self._script_context(pid)),
            "style_rules": [{"kind": r["kind"], "text": r.get("text", "")} for r in self._style_rules()],
            # VID1-08: what the quality gate found in the current draft.
            "quality_findings": await self._quality_findings(pid),
        }

    async def _script_context(self, pid: str) -> dict[str, Any]:
        from agntspace.video.narrate import is_narrated
        from agntspace.video.script import ScriptService

        source = await self.store.get_source(pid, "combined")
        view = await ScriptService(self.svc).view(pid)
        beats = [{k: b.get(k) for k in ("section", "narration", "visual", "said", "start_word", "end_word")}
                 for b in view.get("aligned") or []]
        return {"camera": not is_narrated(source), "script_beats": beats}

    def _style_rules(self) -> list[dict[str, Any]]:
        from agntspace.video.style_rules import active_rules

        return active_rules(getattr(self.edit, "_vault_root", None))

    async def _approved_examples(self, pid: str, language: str) -> list[dict[str, Any]]:
        from agntspace.video.approved import ApprovedWorkService

        words = await self.store.all_words(pid)
        return await ApprovedWorkService(self.svc).examples(language, " ".join(w["text"] for w in words),
                                                           exclude_project=pid)

    async def _quality_findings(self, pid: str) -> list[dict[str, Any]]:
        from agntspace.video.quality_service import QualityService

        try:
            q = await QualityService(self.svc).state(pid)
        except Exception:  # noqa: BLE001 — the findings are an addition; the draft runs without them
            log.debug("quality findings unavailable for the visuals draft", exc_info=True)
            return []
        return [{"rule": f["rule"], "severity": f["severity"], "item_id": f["item_id"], "detail": f["detail"]}
                for f in q["findings"] if not f["dismissed"]][:20]

    def _effect_budget(self, edited_ms: int) -> int:
        per_minute = float(self.edit.effect_rules().get("max_per_minute", 3))
        return max(1, math.floor(per_minute * max(edited_ms, 0) / 60_000))

    def _budget(self, edited_ms: int) -> int:
        per_minute = float(self._cfg().get("max_per_minute", 4))
        return max(1, math.floor(per_minute * max(edited_ms, 0) / 60_000))

    # ── the job ───────────────────────────────────────────────────────

    async def run(self, job_id: str, *, agent: Any) -> dict[str, Any]:
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        pid = job["video_project_id"]
        if job["cancel_requested"]:
            await self.store.update_job(job_id, status="cancelled")
            return {"ok": True, "status": "cancelled"}
        await self.store.update_job(job_id, status="running", phase="agent", progress=0.2,
                                    error_reason=None, error_detail=None)
        if agent is None:
            await self._fail(job_id, "No agent is available in this process to suggest visuals.")
            raise VisualsNotProposed("no agent available")
        try:
            args = await self.skill_args(pid)
            await agent.invoke_skill("video-visuals", args, agent_name="video-producer", caller="video_visuals_draft")
        except Exception as exc:
            await self._fail(job_id, f"The agent could not suggest visuals: {type(exc).__name__}: {exc}"[:2000])
            raise
        after = await self.store.get_job(job_id)
        if not after or after.get("phase") != _PROPOSED_PHASE:
            await self._fail(job_id, "The agent finished without proposing visuals "
                                     "(it never called propose_video_overlays).")
            raise VisualsNotProposed(job_id)
        await self.store.update_job(job_id, status="completed", progress=1.0, error_reason=None, error_detail=None)
        self.svc._emit("system", "video_visuals_draft_applied", "Visuals were suggested for a recording",
                       {"project": pid})
        # VID1-08: the gate checks the draft before the person sees it.
        check = None
        try:
            from agntspace.video.quality_service import QualityService

            check = (await QualityService(self.svc).request(pid))["id"]
        except Exception:  # noqa: BLE001 — the draft stands; the Quality tab then reads "not run"
            log.warning("could not queue the quality check after a visuals draft", exc_info=True)
        return {"ok": True, "status": "completed", "quality_job": check}

    async def _fail(self, job_id: str, detail: str) -> None:
        await self.store.update_job(job_id, status="failed", error_reason="video_visuals_draft_failed",
                                    error_detail=detail)

    # ── the agent tool ────────────────────────────────────────────────

    async def propose(self, pid: str, *, base_revision: int | None, overlays: list[Any],
                      agent_key: str | None = "video-producer") -> dict[str, Any]:
        """Validate the agent's overlays and apply the accepted ones as one
        revision. Every refusal carries a reason (Rule 16: the agent may only
        report what this returns as applied)."""
        state = await self.edit.state(pid)
        words = await self.store.all_words(pid)
        n = len(words)
        language = state["language"] or "und"
        templates = self.edit.templates()
        kit = brand_kit.load(getattr(self.edit, "_vault_root", None))
        lint_cfg = composition.lint_config(getattr(self.svc, "_skills", None))
        # In play order (VID1-15), so windows are in output time when passages moved.
        kept = [Span(int(r["start_ms"]), int(r["end_ms"])) for r in state.get("sequence_ranges") or state["kept_ranges"]]
        suppressed = await suppressed_pairs(self.store, language)
        no_visual = await refused_ranges(self.store, pid)
        from agntspace.video.style_rules import forbidden

        avoid = forbidden(self._style_rules())
        on_now = [o for o in state["overlays"] if o["state"] in ("on", "lint_failed")]
        budget = self._budget(state["edited_ms"])
        share = float(self._cfg().get("wild_card_share", 0.2))
        accepted: list[dict[str, Any]] = []
        refused: list[dict[str, Any]] = []

        def refuse(raw: Any, reason: str, detail: str) -> None:
            refused.append({"overlay": raw, "reason": reason, "detail": detail})

        for raw in overlays if isinstance(overlays, list) else []:
            ov = raw if isinstance(raw, dict) else {}
            a, b = _int(ov.get("start_word")), _int(ov.get("end_word"))
            spec = templates.get(str(ov.get("template") or ""))
            why = str(ov.get("why") or "").strip()
            if spec is None:
                refuse(raw, "video_overlay_bad_template", "no template by that name; call list_video_templates")
                continue
            if a is None or b is None or not (0 <= a <= b < n):
                refuse(raw, "video_edit_bad_range", f"needs 0 <= start_word <= end_word < {n}")
                continue
            if not why:
                refuse(raw, "no_why", "every overlay needs a one-line reason the person will read")
                continue
            try:
                params = validate_params(spec, ov.get("params") or {})
            except TemplateParamError as exc:
                refuse(raw, "video_overlay_bad_params", exc.detail)
                continue
            if any(a <= rb and ra <= b for ra, rb in no_visual):
                refuse(raw, "removed_by_person", "the person removed a visual on these words; leave them plain")
                continue
            if pair_key(spec.id, overlay_text(params, spec)) in suppressed:
                refuse(raw, "suppressed_pair", "the person removed this template with this text before")
                continue
            if spec.id in avoid["template"]:
                refuse(raw, "style_rule", "a style rule the person approved says not to use this template")
                continue
            # VID1-14: every figure, name, date and quote cites the words it
            # came from, and those words must really contain it (Rule 16).
            try:
                origins = facts.validate_origins(ov.get("origins"), n)
            except ValueError as exc:
                refuse(raw, "video_overlay_bad_origin", str(exc))
                continue
            problems_f = facts.origin_problems({"params": params, "origins": origins}, spec, words)
            if problems_f:
                p0 = problems_f[0]
                refuse(raw, p0["reason"], f"{p0['detail']} Cite the words with origins: "
                       f"{{\"{p0['param']}\": {{\"kind\": \"transcript\", \"start_word\": i, \"end_word\": j}}}}.")
                continue
            candidate = {"id": "candidate", "template": spec.id, "params": params, "start_word": a, "end_word": b,
                         "lead_ms": 0, "hold_ms": 0, "status": "applied"}
            (win,) = overlay_windows([candidate], words, kept, templates)
            if win["state"] == "off_edit":
                refuse(raw, "video_overlay_off_edit", "every one of these words is cut from the edit")
                continue
            fragment, _ = composition.fill(spec, params)
            problems = composition.lint(fragment, kit, lint_cfg)
            if problems:
                refuse(raw, "video_overlay_lint_failed", problems[0]["detail"])
                continue
            if len(on_now) + len(accepted) >= budget:
                refuse(raw, "over_budget", f"at most {budget} overlays fit this edit's length")
                continue
            wild = bool(ov.get("wild_card"))
            if wild:
                total = len(on_now) + len(accepted) + 1
                wild_now = sum(1 for o in on_now if o.get("wild_card")) + sum(1 for o in accepted if o["wild_card"])
                if wild_now + 1 > max(1, math.floor(share * total)):
                    refuse(raw, "too_many_wild_cards", f"at most {share:.0%} of the visuals may be wild cards")
                    continue
            op = {"op": "add_overlay", "template": spec.id, "params": params, "start_word": a, "end_word": b,
                  "why": why[:300], "wild_card": wild}
            if origins:
                op["origins"] = origins
            for key in ("lead_ms", "hold_ms"):
                if _int(ov.get(key)) is not None:
                    op[key] = ov[key]
            accepted.append(op)
        head = state["head_revision"]
        if accepted:
            try:
                out = await self.edit.apply(pid, base_revision=base_revision, ops=accepted, author="agent",
                                            agent_key=agent_key, summary=f"Agent visuals: {len(accepted)} overlay(s)")
            except EditConflict as exc:
                return {"ok": False, "reason": "video_edit_conflict", "head_revision": exc.head,
                        "detail": "The edit changed meanwhile; read it again with get_video_edit and propose on the new head.",
                        "applied": [], "refused": refused}
            head = out["head_revision"]
        await self._mark_proposed(pid)
        return {"ok": True, "head_revision": head, "applied": accepted, "refused": refused,
                "applied_count": len(accepted), "refused_count": len(refused), "budget": budget}

    async def propose_effects(self, pid: str, *, base_revision: int | None, effects: list[Any],
                              layouts: list[Any] | None = None, agent_key: str | None = "video-producer") -> dict[str, Any]:
        """Validate the agent's footage effects and camera-full passages
        (VID1-16 spec 8) and apply the accepted ones as one revision. Every
        refusal carries a reason (Rule 16: only what this returns as applied
        may be reported as done)."""
        from agntspace.video.effects import (
            EffectParamError,
            check_region,
            effect_windows,
            validate_params,
        )

        state = await self.edit.state(pid)
        words = await self.store.all_words(pid)
        n = len(words)
        project = await self.store.get_project(pid) or {}
        ctx = self.edit.effect_context(project)
        rules = ctx["rules"]
        # In play order (VID1-15), so windows are in output time when passages moved.
        kept = [Span(int(r["start_ms"]), int(r["end_ms"])) for r in state.get("sequence_ranges") or state["kept_ranges"]]
        refused_here = await refused_effect_ranges(self.store, pid)
        from agntspace.video.style_rules import forbidden

        avoid_effects = forbidden(self._style_rules())["effect"]
        on_now = [e for e in state["effects"] if e["state"] in ("on", "hidden_by_layout")]
        budget = self._effect_budget(state["edited_ms"])
        zooms = [(e["start_word"], e["end_word"]) for e in on_now if e["type"] == "zoom"]
        accepted: list[dict[str, Any]] = []
        refused: list[dict[str, Any]] = []

        def refuse(raw: Any, reason: str, detail: str) -> None:
            refused.append({"item": raw, "reason": reason, "detail": detail})

        def blocked(kind: str, a: int, b: int) -> bool:
            return any(t == kind and a <= rb and ra <= b for t, ra, rb in refused_here)

        for raw in effects if isinstance(effects, list) else []:
            ef = raw if isinstance(raw, dict) else {}
            kind = str(ef.get("type") or "")
            a, b = _int(ef.get("start_word")), _int(ef.get("end_word"))
            why = str(ef.get("why") or "").strip()
            if kind in avoid_effects:
                refuse(raw, "style_rule", "a style rule the person approved says not to use this effect")
                continue
            try:
                params = validate_params(kind, ef.get("params") or {}, rules)
                region = check_region(ef.get("region"), rules, ctx["protected"])
            except EffectParamError as exc:
                refuse(raw, exc.reason, exc.detail)
                continue
            if a is None or b is None or not (0 <= a <= b < n):
                refuse(raw, "video_edit_bad_range", f"needs 0 <= start_word <= end_word < {n}")
                continue
            if not why:
                refuse(raw, "no_why", "every effect needs a one-line reason the person will read")
                continue
            if blocked(kind, a, b):
                refuse(raw, "removed_by_person", f"the person removed a {kind} on these words; leave them")
                continue
            if kind == "zoom" and any(a <= zb and za <= b for za, zb in zooms):
                refuse(raw, "video_effect_overlap", "another zoom already covers these words")
                continue
            (win,) = effect_windows([{"id": "candidate", "type": kind, "start_word": a, "end_word": b, "lead_ms": 0,
                                      "hold_ms": 0, "status": "applied"}], words, kept, rules)
            if win["state"] == "off_edit":
                refuse(raw, "video_overlay_off_edit", "every one of these words is cut from the edit")
                continue
            if len(on_now) + len(accepted) >= budget:
                refuse(raw, "over_budget", f"at most {budget} effects fit this edit's length")
                continue
            if kind == "zoom":
                zooms.append((a, b))
            accepted.append({"op": "add_effect", "type": kind, "region": region, "params": params, "start_word": a,
                             "end_word": b, "why": why[:300], "wild_card": bool(ef.get("wild_card"))})
        for raw in layouts if isinstance(layouts, list) else []:
            lay = raw if isinstance(raw, dict) else {}
            a, b = _int(lay.get("start_word")), _int(lay.get("end_word"))
            if lay.get("mode") != "camera_full":
                refuse(raw, "video_edit_bad_op", "mode must be camera_full")
                continue
            if a is None or b is None or not (0 <= a <= b < n):
                refuse(raw, "video_edit_bad_range", f"needs 0 <= start_word <= end_word < {n}")
                continue
            if blocked("camera_full", a, b):
                refuse(raw, "removed_by_person", "the person removed a camera-full passage on these words")
                continue
            accepted.append({"op": "set_layout", "mode": "camera_full", "start_word": a, "end_word": b})
        head = state["head_revision"]
        if accepted:
            try:
                out = await self.edit.apply(pid, base_revision=base_revision, ops=accepted, author="agent",
                                            agent_key=agent_key, summary=f"Agent effects: {len(accepted)} change(s)")
            except EditConflict as exc:
                return {"ok": False, "reason": "video_edit_conflict", "head_revision": exc.head,
                        "detail": "The edit changed meanwhile; read it again with get_video_edit and propose on the new head.",
                        "applied": [], "refused": refused}
            head = out["head_revision"]
        await self._mark_proposed(pid)
        return {"ok": True, "head_revision": head, "applied": accepted, "refused": refused,
                "applied_count": len(accepted), "refused_count": len(refused), "budget": budget}

    async def _mark_proposed(self, pid: str) -> None:
        job = await self.store.active_job(pid, kind=_KIND)
        if job is not None:
            await self.store.update_job(job["id"], phase=_PROPOSED_PHASE, progress=0.9)
