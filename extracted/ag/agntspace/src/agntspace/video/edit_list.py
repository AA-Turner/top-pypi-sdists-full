"""The edit list of one project (VID1-02 spec sections 2 and 6).

``EditListService`` is the ONE path every surface takes: the routes, the CLI
(through the routes), the ``get_video_edit`` / ``propose_video_cuts`` tools and
the first-cut draft job. It reads the head revision, applies typed operations
as one new revision, and turns the person's changes to SUGGESTED cuts into
correction rows (Rule 27) that the next draft reads back.

What counts as a correction (spec section 6, property a): restoring a cut the
engine or the agent made, re-cutting such a cut after restoring it, and
cutting words the draft kept. The person changing their own cuts is not.
"""

from __future__ import annotations

from collections import Counter
from typing import Any

from agntspace.video.edit_config import load_edit_config
from agntspace.video.edit_ops import applied_cuts, apply_ops
from agntspace.video.edit_schema import empty_document, upgrade_document
from agntspace.video.edit_store import VideoEditStore
from agntspace.video.edit_times import (
    compute_cuts,
    edited_ms,
    kept_ranges,
    padding_from,
    sequence_spans,
)

__all__ = ["EditListService", "NoTranscript", "speech_role"]

_CONTEXT_WORDS = 4  # arch:deterministic — how many neighbouring words a correction row quotes (display only)


class NoTranscript(Exception):
    """The project has no transcript yet, so there is nothing to cut."""


def speech_role(project: dict[str, Any]) -> str:
    return "camera" if project.get("layout") == "two_files" else "combined"


def _text(words: list[dict[str, Any]], a: int, b: int) -> str:
    return " ".join(w["text"].strip() for w in words[max(0, a): max(0, b)]).strip()


def _overlay_facts(overlay: dict[str, Any], spec: Any, words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each fact param of an overlay with its origin and, if the origin is
    missing or does not hold the value, the problem (VID1-14). The inspector,
    the gate and the proposal check all read ``video/facts.py``, so they
    cannot disagree about what is a fact."""
    from agntspace.video import facts

    params = overlay.get("params") or {}
    origins = overlay.get("origins") or {}
    problems = {p["param"]: p for p in facts.origin_problems(overlay, spec, words)}
    out = []
    for name, kind in facts.fact_params(spec, params).items():
        origin = origins.get(name)
        row: dict[str, Any] = {"param": name, "kind": kind, "origin": origin,
                               "problem": (problems.get(name) or {}).get("reason")}
        if isinstance(origin, dict) and origin.get("kind") == "transcript":
            row["words"] = _text(words, int(origin["start_word"]), int(origin["end_word"]) + 1)
        out.append(row)
    return out


def _context(words: list[dict[str, Any]], after: int, before: int) -> str:
    left = _text(words, max(0, after + 1 - _CONTEXT_WORDS), after + 1)
    right = _text(words, before, before + _CONTEXT_WORDS)
    return f"{left} [...] {right}".strip()


class EditListService:
    def __init__(self, store: VideoEditStore, *, skills: Any = None, vault_root: Any = None) -> None:
        self.store = store
        self._skills = skills
        self._vault_root = vault_root

    def config(self) -> dict[str, Any]:
        return load_edit_config(self._skills)

    def templates(self) -> dict[str, Any]:
        """The overlay template library: shipped plus the person's own."""
        from agntspace.video.templates import load_templates

        return load_templates(self._vault_root)

    async def _basis(self, pid: str) -> dict[str, Any]:
        project = await self.store.get_project(pid)
        if project is None:
            raise KeyError(pid)
        summary = await self.store.transcript_summary(pid)
        if summary is None:
            raise NoTranscript(pid)
        words = await self.store.all_words(pid)
        source = await self.store.get_source(pid, speech_role(project))
        duration_ms = int(float(((source or {}).get("probe") or {}).get("duration") or 0.0) * 1000)
        if words and duration_ms < int(words[-1]["end_ms"]):
            duration_ms = int(words[-1]["end_ms"])
        return {"project": project, "transcript": summary, "words": words, "duration_ms": duration_ms}

    async def state(self, pid: str) -> dict[str, Any]:
        """The head document with its computed times: what the Cut tab, the
        agent and the render all read (one helper, Rule 25)."""
        basis = await self._basis(pid)
        head = await self.store.head_revision(pid)
        _head_no, redo = await self.store.edit_pointers(pid)
        doc = _current(head, basis)
        return self._describe(basis, doc, head, redo)

    def _describe(self, basis: dict[str, Any], doc: dict[str, Any], head: dict[str, Any] | None,
                  redo: int | None) -> dict[str, Any]:
        words, duration = basis["words"], basis["duration_ms"]
        pad = padding_from(self.config())
        spans = compute_cuts(doc, words, duration, pad)
        kept_in_order = kept_ranges(spans, duration)
        # Output order (VID1-15): every window below is computed on this list.
        kept = sequence_spans(kept_in_order, doc.get("sequence"), words, duration)
        by_id = {cid: (s.start_ms, s.end_ms) for s in spans for cid in s.cut_ids}
        cuts = []
        for cut in sorted(doc["cuts"], key=lambda c: (c["after_word"], c["before_word"])):
            span = by_id.get(cut["id"])
            cuts.append({**cut, "words": _text(words, cut["after_word"] + 1, cut["before_word"]),
                         "start_ms": span[0] if span else None, "end_ms": span[1] if span else None})
        counts = Counter(r for c in applied_cuts(doc) for r in (c.get("reasons") or [c["reason"]]))
        overlays = self._describe_overlays(doc, words, kept)
        effects, layouts = self._describe_effects(doc, words, kept)
        return {
            "head_revision": head["revision"] if head else None,
            "can_undo": bool(head and head.get("parent_revision") is not None),
            "can_redo": redo is not None,
            "document": doc,
            "cuts": cuts,
            "cut_ranges": [{"start_ms": s.start_ms, "end_ms": s.end_ms, "cut_ids": list(s.cut_ids)} for s in spans],
            "kept_ranges": [{"start_ms": s.start_ms, "end_ms": s.end_ms} for s in kept_in_order],
            # The kept ranges in the order they PLAY: what the preview follows.
            "sequence_ranges": [{"start_ms": s.start_ms, "end_ms": s.end_ms} for s in kept],
            "passages": _passages(doc.get("sequence"), words),
            "original_ms": duration,
            "edited_ms": edited_ms(kept),
            "counts": dict(counts),
            "overlays": overlays,
            "overlay_counts": dict(Counter(o["state"] for o in overlays)),
            "effects": effects,
            "effect_counts": dict(Counter(e["state"] for e in effects)),
            "layouts": layouts,
            "language": basis["transcript"]["language"],
            "edit_of_earlier_transcript": bool(head) and head["document"].get("transcript_id") != basis["transcript"]["id"],
            "word_count": len(words),
            # The limits a hand edit must keep (the page clamps to them; the
            # operation is the check).
            "hand_edits": self.hand_rules(),
        }

    def effect_rules(self) -> dict[str, Any]:
        from agntspace.video.effects import rules_from

        return rules_from(self.config())

    def effect_context(self, project: dict[str, Any]) -> dict[str, Any]:
        """What the effect ops check against: the YAML rules and, for a one-file
        recording, the presenter's box (effects act on the screen picture only)."""
        protected = []
        if project.get("layout") == "one_file" and isinstance(project.get("camera_box"), dict):
            protected.append({k: float(project["camera_box"][k]) for k in ("x", "y", "w", "h")})
        return {"rules": self.effect_rules(), "protected": protected}

    def _describe_effects(self, doc: dict[str, Any], words: list[dict[str, Any]],
                          kept: list[Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Effects and layouts with their windows. An effect inside a
        camera-full passage is ``hidden_by_layout``: kept, reported, not drawn."""
        from agntspace.video.effects import effect_windows, hidden_by_layout, layout_windows

        layouts_doc = doc.get("layouts") or []
        layout_rows = [{**lay, **win} for lay, win in zip(layouts_doc, layout_windows(layouts_doc, words, kept),
                                                           strict=True)]
        effects_doc = doc.get("effects") or []
        rows = []
        for ef, win in zip(effects_doc, effect_windows(effects_doc, words, kept, self.effect_rules()), strict=True):
            row = {**ef, **win}
            if hidden_by_layout(row, layout_rows):
                row["state"] = "hidden_by_layout"
            rows.append(row)
        order = {"on": 0, "hidden_by_layout": 1, "off_edit": 2, "removed": 3}
        rows.sort(key=lambda r: (order.get(r["state"], 4), r["start_ms"] if r["start_ms"] is not None else 0,
                                 r["start_word"]))
        layout_rows.sort(key=lambda r: r["start_word"])
        return rows, layout_rows

    def _describe_overlays(self, doc: dict[str, Any], words: list[dict[str, Any]], kept: list[Any]) -> list[dict[str, Any]]:
        """Each overlay with its window (``overlay_times``) and its template's
        title, in time order; removed and off-edit ones last."""
        from agntspace.video.overlay_times import overlay_windows

        overlays = doc.get("overlays") or []
        if not overlays:
            return []
        from agntspace.video import brand_kit, composition
        from agntspace.video.templates import TemplateParamError, validate_params

        templates = self.templates()
        kit = brand_kit.load(self._vault_root)
        lint_cfg = composition.lint_config(self._skills)
        rows = []
        for ov, win in zip(overlays, overlay_windows(overlays, words, kept, templates), strict=True):
            spec = templates.get(ov["template"])
            row = {**ov, **win, "template_title": spec.title if spec else ov["template"],
                   "template_kind": spec.kind if spec else None, "template_missing": spec is None, "lint": []}
            if spec is not None and row["state"] == "on":
                # The same check the render makes: an overlay that would not be
                # drawn says so here, before anyone renders (spec 3, 10).
                try:
                    fragment, _ = composition.fill(spec, validate_params(spec, ov.get("params") or {}))
                    row["lint"] = composition.lint(fragment, kit, lint_cfg)
                except TemplateParamError as exc:
                    row["lint"] = [{"rule": "params", "detail": exc.detail}]
                if row["lint"]:
                    row["state"] = "lint_failed"
            row["facts"] = _overlay_facts(ov, spec, words) if spec is not None else []
            rows.append(row)
        order = {"on": 0, "lint_failed": 1, "off_edit": 2, "removed": 3}
        rows.sort(key=lambda r: (order.get(r["state"], 3), r["start_ms"] if r["start_ms"] is not None else 0,
                                 r["start_word"]))
        return rows

    async def revision_view(self, pid: str, revision: int) -> dict[str, Any]:
        """One revision of the history with its cuts and lengths, computed by
        the same helper as the head (the history inspector reads this).
        Raises ``KeyError`` for an unknown revision."""
        basis = await self._basis(pid)
        row = await self.store.get_revision(pid, int(revision))
        if row is None:
            raise KeyError(revision)
        head, redo = await self.store.edit_pointers(pid)
        out = self._describe(basis, _current(row, basis), row, redo)
        out.update({"revision": row["revision"], "parent_revision": row["parent_revision"], "author": row["author"],
                    "agent_key": row["agent_key"], "summary": row["summary"], "created_at": row["created_at"],
                    "is_head": row["revision"] == head, "head": head})
        return out

    async def restore_revision(self, pid: str, *, base_revision: int | None, revision: int) -> dict[str, Any]:
        """Make an earlier revision's edit the current one, as a NEW revision
        by the person (spec 9: "Restore this version"); the history keeps
        everything, so this can itself be undone."""
        basis = await self._basis(pid)
        row = await self.store.get_revision(pid, int(revision))
        if row is None:
            raise KeyError(revision)
        doc = _current(row, basis)
        await self.store.write_revision(pid, base_revision=base_revision, author="user",
                                        ops=[{"op": "restore_revision", "revision": int(revision)}],
                                        summary=f"Back to revision {int(revision)}", document=doc)
        out = await self.state(pid)
        out["corrections_recorded"] = 0
        return out

    async def render_basis(self, pid: str, revision: int | None) -> dict[str, Any]:
        """What a render of ``revision`` needs: the words, the document at
        that revision (``0`` or ``None`` = no edit, the whole recording), its
        cut spans and kept ranges, computed by the same helper the page uses.
        Raises ``KeyError`` for an unknown revision."""
        basis = await self._basis(pid)
        row = await self.store.get_revision(pid, int(revision)) if revision else None
        if revision and row is None:
            raise KeyError(revision)
        doc = _current(row, basis)
        spans = compute_cuts(doc, basis["words"], basis["duration_ms"], padding_from(self.config()))
        kept = sequence_spans(kept_ranges(spans, basis["duration_ms"]), doc.get("sequence"), basis["words"],
                              basis["duration_ms"])
        return {**basis, "document": doc, "revision": int(revision or 0), "cuts": spans, "kept": kept}

    def hand_rules(self) -> dict[str, Any]:
        """The ``hand_edits`` block of the video-edit YAML (VID1-15), with the
        voice cleanup levels a ``set_audio`` may name (VID1-18)."""
        from agntspace.video.voice import level_names

        cfg = self.config()
        block = cfg.get("hand_edits")
        from agntspace.video.sound import effect_names, music_bounds

        return {**(block if isinstance(block, dict) else {}), "voice_levels": level_names(cfg),
                "sound_effects": effect_names(cfg), "music_gain": music_bounds(cfg)}

    async def apply(self, pid: str, *, base_revision: int | None, ops: list[Any], author: str,
                    summary: str | None = None, agent_key: str | None = None) -> dict[str, Any]:
        """``ops`` as one revision by ``author``. Raises ``EditOpError`` for a
        bad op and ``EditConflict`` for a stale base; returns the new state and
        the correction rows written."""
        basis = await self._basis(pid)
        head = await self.store.head_revision(pid)
        before = _current(head, basis)
        needs_templates = any(isinstance(op, dict) and str(op.get("op", "")).endswith("_overlay") for op in ops)
        needs_effects = any(isinstance(op, dict) and str(op.get("op", "")).endswith("_effect") for op in ops)
        after = apply_ops(before, ops, author=author, word_count=len(basis["words"]),
                          templates=self.templates() if needs_templates else None,
                          effects=self.effect_context(basis["project"]) if needs_effects else None,
                          hand=self.hand_rules(), layout=basis["project"].get("layout"))
        line = summary or _summarize(ops)
        await self.store.write_revision(pid, base_revision=base_revision, author=author, ops=ops, summary=line,
                                        document=after, agent_key=agent_key)
        written = overlay_written = effect_written = 0
        if author == "user":
            written = await self._record_corrections(pid, basis, before, ops)
            written += await self._record_adjusted_cuts(pid, basis, before, ops)
            await self._remember_camera_box(pid, after, ops)
            overlay_written = await self._record_overlay_corrections(pid, basis, before, after, ops)
            effect_written = await self._record_effect_corrections(pid, basis, before, after, ops)
        out = await self.state(pid)
        out["corrections_recorded"] = written
        out["overlay_corrections_recorded"] = overlay_written
        out["effect_corrections_recorded"] = effect_written
        return out

    async def undo(self, pid: str, *, base_revision: int | None) -> dict[str, Any]:
        await self.store.undo(pid, base_revision=base_revision)
        return await self.state(pid)

    async def redo(self, pid: str, *, base_revision: int | None) -> dict[str, Any]:
        await self.store.redo(pid, base_revision=base_revision)
        return await self.state(pid)

    async def _record_corrections(self, pid: str, basis: dict[str, Any], before: dict[str, Any],
                                  ops: list[Any]) -> int:
        words, language = basis["words"], basis["transcript"]["language"] or "und"
        by_id = {c["id"]: c for c in before.get("cuts", [])}
        cut_before = {i for c in applied_cuts(before) for i in range(c["after_word"] + 1, c["before_word"])}
        written = 0
        for op in ops:
            kind = op.get("op") if isinstance(op, dict) else None
            if kind in ("restore", "recut"):
                cut = by_id.get(op.get("cut_id"))
                if cut is None:
                    continue
                suggested = [a for a in (cut.get("authors") or [cut["author"]]) if a != "user"]
                if not suggested:
                    continue  # the person's own cut: not a correction (Rule 27a)
                for reason in [r for r in (cut.get("reasons") or [cut["reason"]]) if r != "user"]:
                    silence = None
                    if reason == "dead_air" and cut["after_word"] >= 0 and cut["before_word"] < len(words):
                        silence = int(words[cut["before_word"]]["start_ms"]) - int(words[cut["after_word"]]["end_ms"])
                    await self.store.add_correction(
                        pid=pid, action="restored" if kind == "restore" else "recut", reason=reason,
                        suggested_by=suggested[0], words=_text(words, cut["after_word"] + 1, cut["before_word"]),
                        context=_context(words, cut["after_word"], cut["before_word"]), language=language,
                        silence_ms=silence)
                    written += 1
            elif kind == "cut":
                # "Words the draft kept" needs a draft: with no engine or
                # agent cut in the edit, nothing was suggested, so this is
                # the person's own editing, not a correction (Rule 27a).
                drafted = any(a != "user" for c in before.get("cuts", []) for a in (c.get("authors") or [c["author"]]))
                if not drafted:
                    continue
                a, b = op.get("after_word"), op.get("before_word")
                if not isinstance(a, int) or not isinstance(b, int):
                    continue
                newly = [i for i in range(a + 1, b) if i not in cut_before]
                if not newly:
                    continue
                await self.store.add_correction(
                    pid=pid, action="user_cut", reason=None, suggested_by=None,
                    words=" ".join(words[i]["text"].strip() for i in newly), context=_context(words, a, b),
                    language=language)
                written += 1
        return written


    async def _record_adjusted_cuts(self, pid: str, basis: dict[str, Any], before: dict[str, Any],
                                    ops: list[Any]) -> int:
        """Moving the edge of a SUGGESTED cut (VID1-15 spec 6). Words given
        back are a partial restore of each reason the cut had (the learner
        suppresses them like a restore); words newly cut are the person
        cutting what the draft kept. The person's own cuts are not
        corrections (Rule 27a)."""
        words, language = basis["words"], basis["transcript"]["language"] or "und"
        by_id = {c["id"]: c for c in before.get("cuts", [])}
        written = 0
        for op in ops:
            if not isinstance(op, dict) or op.get("op") != "adjust_cut":
                continue
            cut = by_id.get(op.get("cut_id"))
            if cut is None:
                continue
            suggested = [a for a in (cut.get("authors") or [cut["author"]]) if a != "user"]
            if not suggested:
                continue
            old = set(range(cut["after_word"] + 1, cut["before_word"]))
            a = op.get("after_word", cut["after_word"])
            b = op.get("before_word", cut["before_word"])
            new = set(range(int(a) + 1, int(b)))
            given_back = sorted(old - new)
            newly_cut = sorted(new - old)
            ctx = _context(words, int(a), int(b))
            if given_back:
                text = " ".join(words[i]["text"].strip() for i in given_back)
                for reason in [r for r in (cut.get("reasons") or [cut["reason"]]) if r != "user"]:
                    await self.store.add_correction(pid=pid, action="adjusted", reason=reason,
                                                    suggested_by=suggested[0], words=text, context=ctx,
                                                    language=language)
                    written += 1
            if newly_cut:
                await self.store.add_correction(pid=pid, action="user_cut", reason=None, suggested_by=None,
                                                words=" ".join(words[i]["text"].strip() for i in newly_cut),
                                                context=ctx, language=language)
                written += 1
        return written

    async def _remember_camera_box(self, pid: str, after: dict[str, Any], ops: list[Any]) -> None:
        """A camera box the person placed is also the project's box, which the
        next project's suggestion reads (``suggest_camera_box``)."""
        if any(isinstance(op, dict) and op.get("op") == "set_camera_box" for op in ops) and after.get("camera_box"):
            await self.store.set_camera_box(pid, after["camera_box"], "user")

    async def _record_overlay_corrections(self, pid: str, basis: dict[str, Any], before: dict[str, Any],
                                          after: dict[str, Any], ops: list[Any]) -> int:
        """The person's changes to SUGGESTED overlays (spec 6): removing,
        restoring or editing an agent overlay, and adding one where a visuals
        draft exists. Their changes to their own overlays are not corrections
        (Rule 27a)."""
        from agntspace.video.visual_learning import overlay_text

        templates = self.templates()
        words, language = basis["words"], basis["transcript"]["language"] or "und"
        old = {o["id"]: o for o in before.get("overlays") or []}
        new = {o["id"]: o for o in after.get("overlays") or []}
        drafted = any(o.get("author") == "agent" for o in old.values())
        written = 0

        async def record(action: str, ov: dict[str, Any], **extra: Any) -> None:
            await self.store.add_overlay_correction(
                pid=pid, action=action, template=ov["template"], text=overlay_text(ov.get("params"), templates.get(ov["template"])),
                words=_text(words, ov["start_word"], ov["end_word"] + 1), language=language,
                start_word=ov["start_word"], end_word=ov["end_word"], **extra)

        def snap(ov: dict[str, Any]) -> dict[str, Any]:
            return {k: ov.get(k) for k in ("template", "params", "start_word", "end_word", "lead_ms", "hold_ms",
                                           "transform")}

        for op in ops:
            kind = op.get("op") if isinstance(op, dict) else None
            if kind in ("remove_overlay", "restore_overlay", "update_overlay"):
                prev = old.get(op.get("overlay_id"))
                if prev is None or prev.get("author") != "agent":
                    continue
                if kind == "update_overlay":
                    cur = new.get(prev["id"])
                    if cur is None or snap(cur) == snap(prev):
                        continue
                    await record("edited", cur, before=snap(prev), after=snap(cur))
                else:
                    await record("removed" if kind == "remove_overlay" else "restored", prev)
                written += 1
        if drafted:
            for oid, ov in new.items():
                if oid not in old and ov.get("author") == "user":
                    await record("added", ov)
                    written += 1
        return written


    async def _record_effect_corrections(self, pid: str, basis: dict[str, Any], before: dict[str, Any],
                                         after: dict[str, Any], ops: list[Any]) -> int:
        """The person's changes to SUGGESTED effects and layouts (VID1-16 spec
        9): removing, restoring or editing an agent effect, removing or
        restoring an agent layout, adding one where a visuals draft exists.
        Their own effects are not corrections (Rule 27a). A layout is recorded
        with the type ``camera_full``."""
        words, language = basis["words"], basis["transcript"]["language"] or "und"
        written = 0
        drafted = any(e.get("author") == "agent" for e in (before.get("effects") or []) + (before.get("layouts") or []))

        def snap(e: dict[str, Any]) -> dict[str, Any]:
            return {k: e.get(k) for k in ("type", "region", "params", "start_word", "end_word")}

        for key, id_key, label in (("effects", "effect_id", "effect"), ("layouts", "layout_id", "layout")):
            old = {e["id"]: e for e in before.get(key) or []}
            new = {e["id"]: e for e in after.get(key) or []}
            for op in ops:
                kind = op.get("op") if isinstance(op, dict) else None
                if kind not in (f"remove_{label}", f"restore_{label}", f"update_{label}"):
                    continue
                prev = old.get(op.get(id_key))
                if prev is None or prev.get("author") != "agent":
                    continue
                etype = prev.get("type") or prev.get("mode")
                cur = new.get(prev["id"]) or prev
                text = _text(words, cur["start_word"], cur["end_word"] + 1)
                if kind.startswith("update_"):
                    if snap(cur) == snap(prev):
                        continue
                    await self.store.add_effect_correction(pid=pid, action="edited", effect_type=str(cur.get("type")),
                                                           start_word=cur["start_word"], end_word=cur["end_word"],
                                                           words=text, language=language, before=snap(prev), after=snap(cur))
                else:
                    await self.store.add_effect_correction(
                        pid=pid, action="removed" if kind.startswith("remove_") else "restored", effect_type=str(etype),
                        start_word=prev["start_word"], end_word=prev["end_word"], words=text, language=language)
                written += 1
            if drafted:
                for eid, e in new.items():
                    if eid not in old and e.get("author") == "user":
                        await self.store.add_effect_correction(
                            pid=pid, action="added", effect_type=str(e.get("type") or e.get("mode")),
                            start_word=e["start_word"], end_word=e["end_word"],
                            words=_text(words, e["start_word"], e["end_word"] + 1), language=language)
                        written += 1
        return written


def _current(head: dict[str, Any] | None, basis: dict[str, Any]) -> dict[str, Any]:
    """The head document when it was made on THIS transcript; otherwise an
    empty one. Cuts anchor on word indices, so an edit of an earlier
    transcript (the recording was replaced and prepared again) would cut the
    wrong words; it stays in the history but no longer applies."""
    tid = basis["transcript"]["id"]
    if head and head["document"].get("transcript_id") == tid:
        return upgrade_document(head["document"])
    return empty_document(tid)


def _passages(sequence: list[list[int]] | None, words: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The passages in output order with their first words, for the Cut tab
    and the agent; empty when the words play in the recording's order."""
    if not sequence:
        return []
    out = []
    for i, (a, b) in enumerate(sequence):
        # ``jump``: playback jumps to this passage instead of running on from
        # the word before it in the recording.
        jump = sequence[i - 1][1] + 1 != a if i > 0 else a != 0
        out.append({"index": i, "start_word": a, "end_word": b, "jump": jump,
                    "words": _text(words, a, min(b + 1, a + 8))})
    return out


def _summarize(ops: list[Any]) -> str:
    kinds = Counter(op.get("op") for op in ops if isinstance(op, dict))
    parts = [f"{n} {k}" if n > 1 else str(k) for k, n in kinds.items()]
    return ", ".join(parts) or "edit"
