"""The quality gate's run (VID1-08 spec section 3).

A durable job of kind ``quality_check``. It draws each applied overlay at
three keyframes, composites each over the footage frame at that moment,
runs the code checks (``video/quality.py``), optionally asks a vision model
to look at the composited frames, and stores one run with its findings and
a statement of what was measured, only looked at, and not checked.

The gate fails closed: if the keyframes cannot be drawn the job fails with
a catalog reason and the project reads *Not checked*, never *Passed*. A
vision pass that cannot run does not fail the job; the statement says why
``composition`` was not looked at.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import subprocess
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs
from agntspace.video import brand_kit, captions, composition, overlay_times, quality
from agntspace.video.edit_config import _load
from agntspace.video.edit_list import NoTranscript
from agntspace.video.overlay_times import to_source
from agntspace.video.templates import TemplateParamError, validate_params

log = logging.getLogger(__name__)

__all__ = ["QualityService", "QualityUnavailable", "load_gate_config", "spec_hash"]

_KIND = "quality_check"
_SKILL = "video-quality"


class QualityUnavailable(RuntimeError):
    def __init__(self, detail: str, reason: str = "video_quality_unavailable") -> None:
        super().__init__(detail)
        self.reason = reason


class _Cancelled(Exception):
    pass


def load_gate_config(skills: Any = None) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """The validated rulebook and the run config."""
    return quality.load_rulebook(_load(skills, _SKILL, "rulebook.yaml")), _load(skills, _SKILL, "gate.yaml")


def spec_hash(overlay: dict[str, Any] | None, window: tuple[int | None, int | None] = (None, None)) -> str:
    """What a dismissal is about: the item's template, params and window.
    A changed item gets a new hash and is checked fresh."""
    if overlay is None:
        payload: Any = ["edit", *window]
    else:
        payload = [overlay.get("template"), overlay.get("params"), overlay.get("origins"), *window]
    return hashlib.sha1(json.dumps(payload, sort_keys=True, default=str).encode()).hexdigest()[:16]  # noqa: S324


def _frame_png(ff: str, path: Any, t_ms: int) -> bytes:
    res = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-ss", f"{max(0, t_ms) / 1000:.3f}", "-i", str(path),
                          "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                         capture_output=True, timeout=60, check=False, **no_window_kwargs())
    return res.stdout if res.returncode == 0 else b""


class QualityService:
    def __init__(self, svc: Any, *, llm: Any = None, model_router: Any = None, cost_tracker: Any = None,
                 draw: Any = None) -> None:
        self.svc = svc
        self.store = svc.store
        self.edit = svc.edit_list
        self._llm = llm
        self._router = model_router
        self._costs = cost_tracker
        self._draw = draw

    def config(self) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
        return load_gate_config(getattr(self.svc, "_skills", None))

    def rules_page(self) -> dict[str, Any]:
        rules, _gate = self.config()
        items = [{"id": rid, "title": r["title"], "check": r["check"], "severity": r["severity"], "source": r["source"]}
                 for rid, r in rules.items()]
        return {"items": items, "total": len(items), "has_more": False}

    # ── request and state ─────────────────────────────────────────────

    async def request(self, pid: str) -> dict[str, Any]:
        if await self.store.transcript_summary(pid) is None:
            raise NoTranscript(pid)
        active = await self.store.active_job(pid, kind=_KIND)
        if active is not None:
            return active
        job = await self.store.create_job(pid, kind=_KIND)
        queue = getattr(self.svc, "_work_queue", None)
        if queue is not None:
            wq_id = await queue.enqueue("video_quality_check", {"job_id": job["id"]}, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return await self.store.get_job(job["id"])  # type: ignore[return-value]

    async def state(self, pid: str) -> dict[str, Any]:
        """What the Quality tab, the Render prompt, the CLI and the agent read.

        ``state``: ``not_run`` / ``running`` / ``failed`` (the gate could not
        run: *Not checked*) / ``stale`` (the last check was of an older
        revision) / ``open`` (fail findings to decide) / ``clear``."""
        job = await self.store.latest_job(pid, kind=_KIND)
        run = await self.store.latest_quality_run(pid)
        head = (await self.edit.state(pid))["head_revision"] if await self.store.transcript_summary(pid) else None
        findings: list[dict[str, Any]] = []
        if run is not None:
            dismissed = await self.store.quality_dismissals(pid)
            for f in await self.store.quality_findings(run["id"]):
                d = dismissed.get((f["rule"], f["spec_hash"]))
                findings.append({**f, "dismissed": d is not None, "dismiss_reason": d["reason"] if d else None})
        open_fail = sum(1 for f in findings if f["severity"] == "fail" and not f["dismissed"])
        open_warn = sum(1 for f in findings if f["severity"] == "warn" and not f["dismissed"])
        if job is not None and job["status"] in ("queued", "running"):
            state = "running"
        elif job is not None and job["status"] == "failed":
            state = "failed"
        elif run is None:
            state = "not_run"
        elif (head or 0) != run["revision"]:
            state = "stale"
        else:
            state = "open" if open_fail else "clear"
        return {"state": state, "job": job, "run": run, "head_revision": head, "findings": findings,
                "counts": {"fail": open_fail, "warn": open_warn,
                           "dismissed": sum(1 for f in findings if f["dismissed"])},
                "total": len(findings)}

    # ── decisions ─────────────────────────────────────────────────────

    async def dismiss(self, pid: str, fid: str, reason: str) -> dict[str, Any]:
        f = await self.store.get_quality_finding(pid, fid)
        if f is None:
            raise KeyError(fid)
        await self.store.dismiss_quality(pid, f["rule"], f["spec_hash"], (reason or "").strip()[:500] or "dismissed")
        return {"finding": {**f, "dismissed": True, "dismiss_reason": reason}}

    async def restore(self, pid: str, fid: str) -> dict[str, Any]:
        f = await self.store.get_quality_finding(pid, fid)
        if f is None:
            raise KeyError(fid)
        await self.store.restore_quality(pid, f["rule"], f["spec_hash"])
        return {"finding": {**f, "dismissed": False, "dismiss_reason": None}}

    # ── the run ───────────────────────────────────────────────────────

    async def run(self, job_id: str) -> dict[str, Any]:
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        if job["cancel_requested"]:
            await self.store.update_job(job_id, status="cancelled")
            return {"ok": True, "status": "cancelled"}
        await self.store.update_job(job_id, status="running", phase="plan", progress=0.0, error_reason=None,
                                    error_detail=None)
        pid = job["video_project_id"]
        try:
            return await self._run(job_id, pid)
        except QualityUnavailable as exc:
            await self.store.update_job(job_id, status="failed", error_reason=exc.reason, error_detail=str(exc))
            self.svc._emit("system", "video_quality_failed", "The quality check could not run",
                           {"project": pid, "reason": exc.reason, "detail": str(exc)})
            return {"ok": False, "status": "failed", "reason": exc.reason}
        except _Cancelled:
            await self.store.update_job(job_id, status="cancelled")
            return {"ok": True, "status": "cancelled"}
        except Exception as exc:
            await self.store.update_job(job_id, status="failed", error_reason="video_quality_failed",
                                        error_detail=f"{type(exc).__name__}: {exc}"[:2000])
            raise

    async def _check_cancel(self, job_id: str) -> None:
        job = await self.store.get_job(job_id)
        if job and job.get("cancel_requested"):
            raise _Cancelled()

    async def _run(self, job_id: str, pid: str) -> dict[str, Any]:
        rules, gate = self.config()
        state = await self.edit.state(pid)
        revision = int(state["head_revision"] or 0)
        basis = await self.edit.render_basis(pid, revision)
        words, kept = basis["words"], basis["kept"]
        doc = basis["document"]
        project = await self.store.get_project(pid) or {}
        root = getattr(self.svc._paths, "root_dir", None) if self.svc._paths is not None else None
        kit = brand_kit.load(root)
        canvas = kit.get("canvas") or {}
        width, height = int(canvas.get("width") or 1920), int(canvas.get("height") or 1080)
        templates = self.edit.templates()
        ecfg = self.edit.config()
        fps = int((ecfg.get("render") or {}).get("frame_rate") or 30)
        lang = (basis.get("transcript") or {}).get("language") or "en"
        edited = int(state["edited_ms"] or 0)

        findings: list[dict[str, Any]] = []
        measured: set[str] = set()
        notes: dict[str, str] = {}

        def add(rule_id: str, found: list[dict[str, Any]], overlay: dict[str, Any] | None = None,
                window: tuple[int | None, int | None] = (None, None)) -> None:
            for f in found:
                findings.append({**f, "spec_hash": spec_hash(overlay, window)})

        overlays = [o for o in (doc.get("overlays") or []) if o.get("status") == "applied"]
        by_id = {o["id"]: o for o in overlays}
        windows = overlay_times.overlay_windows(overlays, words, kept, templates) if overlays else []
        win_by_id = {w["id"]: w for w in windows}
        at_ms = {w["id"]: w["start_ms"] for w in windows}

        # 1. the edit: motion, captions, words on screen, budget, dead stretches, facts
        if "move_easing" in rules or "move_length" in rules:
            for f in quality.check_motion(kit, rules):
                add(f["rule"], [f])
            measured |= {r for r in ("move_easing", "move_length") if r in rules}
        if "captions" in rules:
            cues = captions.build_cues(words, kept, ecfg.get("captions") or {})
            add("captions", quality.check_captions(cues, rules["captions"]))
            measured.add("captions")
        if "on_screen_words" in rules:
            items = []
            for ov in overlays:
                win = win_by_id.get(ov["id"])
                spec = templates.get(ov["template"])
                if spec is None or not win or win["state"] != "on":
                    continue
                for name, rule in spec.params.items():
                    value = (ov.get("params") or {}).get(name)
                    if rule.get("type") in ("text", "list") and value:
                        text = " ".join(value) if isinstance(value, list) else str(value)
                        items.append({"item_id": ov["id"], "at_ms": win["start_ms"], "text": text,
                                      "start_word": ov["start_word"], "end_word": ov["end_word"]})
            for f in quality.check_on_screen_words(items, words, rules["on_screen_words"]):
                add("on_screen_words", [f], by_id.get(f["item_id"]))
            measured.add("on_screen_words")
        if "effects_budget" in rules:
            from agntspace.video.visuals_draft import VisualsDraftService

            draft = VisualsDraftService(self.svc)
            live_fx = [e for e in state["effects"] if e.get("state") == "on"]
            add("effects_budget", quality.check_effects_budget(
                overlays=sum(1 for w in windows if w["state"] == "on"), effects=len(live_fx), edited_ms=edited,
                max_overlays=draft._budget(edited), max_effects=draft._effect_budget(edited),
                rule=rules["effects_budget"]))
            measured.add("effects_budget")
        if "dead_stretch" in rules:
            events: list[int] = []
            for row in [*windows, *state["effects"], *state["layouts"]]:
                if row.get("state") == "on":
                    events += [int(row["start_ms"]), int(row["end_ms"])]
            out_t = 0
            for span in kept:
                out_t += span.length_ms
                events.append(out_t)
            add("dead_stretch", quality.check_dead_stretch(events, edited, rules["dead_stretch"]))
            measured.add("dead_stretch")
        if "fact_origin" in rules:
            for f in quality.check_facts(overlays, templates, words, at_ms, rules["fact_origin"]):
                add("fact_origin", [f], by_id.get(f["item_id"]))
            measured.add("fact_origin")

        # 2. keyframes
        await self._check_cancel(job_id)
        await self.store.update_job(job_id, phase="keyframes", progress=0.2)
        kgate = gate.get("keyframes") or {}
        motion = kit.get("motion") or {}
        enter, exit_ms = int(motion.get("enter_ms") or 400), int(motion.get("exit_ms") or 300)
        items = []
        for ov in overlays:
            win = win_by_id.get(ov["id"])
            spec = templates.get(ov["template"])
            if spec is None or not win or win["state"] != "on":
                continue
            try:
                params = validate_params(spec, ov.get("params"))
            except TemplateParamError:
                continue
            dur = int(win["end_ms"]) - int(win["start_ms"])
            settled = min(enter + int(kgate.get("settle_after_enter_ms") or 50), dur // 2)
            before = max(settled, dur - exit_ms - int(kgate.get("before_exit_ms") or 50))
            moments = [{"moment": m, "at_ms": int(win["start_ms"]) + t, "at_s": t / 1000}
                       for m, t in (("settled", settled), ("middle", dur // 2), ("before_exit", before))]
            document = composition.build(spec, params, kit, duration_ms=dur, fps=fps, lang=lang,
                                         seed=composition.overlay_seed(ov["id"]))
            items.append({"id": ov["id"], "template": ov["template"], "document": document, "moments": moments,
                          "window": (int(win["start_ms"]), int(win["end_ms"]))})

        drawn: list[dict[str, Any]] = []
        if items:
            draw = self._draw
            if draw is None:
                from agntspace.video.keyframes import KeyframeError, draw_keyframes

                async def draw(its: list[dict[str, Any]]) -> list[dict[str, Any]]:
                    try:
                        return await draw_keyframes(its, width=width, height=height,
                                                    timeout_s=float((gate.get("run") or {}).get("timeout_s") or 900))
                    except KeyframeError as exc:
                        raise QualityUnavailable(f"The overlays could not be drawn for checking: {exc.detail}") from None
            drawn = await draw(items)

        # 3. backgrounds: the footage frame at each keyframe's moment
        backgrounds = await self._backgrounds(project, kept, [f["at_ms"] for d in drawn for f in d["frames"]], notes)

        # 4. per-keyframe checks
        await self._check_cancel(job_id)
        await self.store.update_job(job_id, phase="checks", progress=0.7)
        protected_fn = self._protected(project, state, gate, ecfg)
        cgate = gate.get("contrast") or {}
        item_by_id = {it["id"]: it for it in items}
        all_frames: list[dict[str, Any]] = []
        composited: list[tuple[str, int, bytes]] = []
        for d in drawn:
            ov = by_id[d["id"]]
            window = item_by_id[d["id"]]["window"]
            for fr in d["frames"]:
                kf = {"item_id": d["id"], "template": ov["template"], "at_ms": fr["at_ms"], "moment": fr["moment"],
                      "canvas": {"w": width, "h": height}, "elements": fr["elements"]}
                bg = backgrounds.get(fr["at_ms"])
                if "contrast" in rules:
                    kf["contrast"] = quality.measure_contrast(
                        fr["elements"], fr["png_bare"], bg, width=width, height=height, rule=rules["contrast"],
                        stride=int(cgate.get("sample_stride") or 2), min_pixels=int(cgate.get("min_text_pixels") or 12),
                        percentile=float(cgate.get("percentile") or 10))
                    add("contrast", quality.check_contrast(kf, rules["contrast"]), ov, window)
                if "safe_area" in rules:
                    add("safe_area", quality.check_safe_area(kf, kit, rules["safe_area"]), ov, window)
                if "text_size" in rules:
                    add("text_size", quality.check_text_size(kf, rules["text_size"]), ov, window)
                if "overflow" in rules:
                    add("overflow", quality.check_overflow(kf, rules["overflow"]), ov, window)
                if "camera_box" in rules:
                    add("camera_box", quality.check_camera_box(kf, protected_fn(fr["at_ms"]), rules["camera_box"]),
                        ov, window)
                all_frames.append(kf)
                if fr["moment"] == "middle":
                    composited.append((d["id"], fr["at_ms"], self._composite(fr["png"], bg, width, height)))
        if items:
            measured |= {r for r in ("contrast", "safe_area", "text_size", "overflow", "camera_box") if r in rules}
            if not any(backgrounds.values()):
                notes["contrast"] = "Measured over black: the footage frames could not be read."
        elif overlays:
            notes.update({r: "No overlay is on screen in this edit." for r in ("contrast", "safe_area", "text_size",
                                                                              "overflow", "camera_box", "overlap")})
        if "overlap" in rules and all_frames:
            for kf in all_frames:
                peers = [o for o in all_frames if o["item_id"] != kf["item_id"] and o["moment"] == "middle"
                         and item_by_id[o["item_id"]]["window"][0] <= kf["at_ms"] < item_by_id[o["item_id"]]["window"][1]]
                if peers:
                    for f in quality.check_overlap([kf, *peers], rules["overlap"]):
                        add("overlap", [f], by_id.get(f["item_id"]))
            measured.add("overlap")
        # One finding per rule + item + kind of problem: three keyframes of the
        # same clipped word are one defect, reported at its first moment.
        findings = _dedupe(findings)

        # 5. the vision pass
        await self.store.update_job(job_id, phase="vision", progress=0.85)
        looked_at: set[str] = set()
        vision = await self._vision(rules, gate, composited, notes)
        if vision.get("looked"):
            looked_at.add("composition")
            for f in vision.get("findings") or []:
                findings.append({**f, "spec_hash": spec_hash(by_id.get(f.get("item_id"))), "source": "vision"})

        dismissed = await self.store.quality_dismissals(pid)
        counts = {"fail": sum(1 for f in findings if f["severity"] == "fail"
                              and (f["rule"], f["spec_hash"]) not in dismissed),
                  "warn": sum(1 for f in findings if f["severity"] == "warn"
                              and (f["rule"], f["spec_hash"]) not in dismissed),
                  "keyframes": len(all_frames), "overlays": len(items)}
        stmt = quality.statement(rules, measured=measured, looked_at=looked_at, notes=notes)
        run = await self.store.save_quality_run(pid, revision=revision, job_id=job_id, counts=counts,
                                                statement=stmt, vision={k: v for k, v in vision.items() if k != "findings"},
                                                findings=findings)
        await self.store.update_job(job_id, status="completed", progress=1.0, phase="done")
        self.svc._emit("system", "video_quality_checked", "The quality gate checked a draft",
                       {"project": pid, "revision": revision, **counts})
        return {"ok": True, "status": "completed", "run_id": run["id"], **counts}

    # ── parts ─────────────────────────────────────────────────────────

    async def _backgrounds(self, project: dict[str, Any], kept: list[Any], moments: list[int],
                           notes: dict[str, str]) -> dict[int, bytes | None]:
        out: dict[int, bytes | None] = {t: None for t in moments}
        if not moments:
            return out
        from agntspace.infra.ffmpeg import resolve

        status = await asyncio.to_thread(resolve)
        if not status.get("ok"):
            notes["contrast"] = "Measured over black: FFmpeg is not usable, so the footage could not be read."
            return out
        role = "screen" if project.get("layout") == "two_files" else "combined"
        source = await self.store.get_source(project.get("id", ""), role)
        if source is None:
            return out
        path = self.svc.source_path(source)
        if not path.is_file():
            return out
        offset = int(project.get("sync_offset_ms") or 0) if role == "screen" else 0
        ff = str(status["ffmpeg"])
        for t in moments:
            out[t] = await asyncio.to_thread(_frame_png, ff, path, to_source(t, kept) - offset) or None
        return out

    def _protected(self, project: dict[str, Any], state: dict[str, Any], gate: dict[str, Any],
                   ecfg: dict[str, Any]) -> Any:
        """Where the presenter is at an output moment: the camera box, or the
        protected centre during a full-frame camera passage."""
        box = project.get("camera_box")
        if project.get("layout") == "two_files" and not isinstance(box, dict):
            box = (ecfg.get("render") or {}).get("camera_box")
        box = {k: float(box[k]) for k in ("x", "y", "w", "h")} if isinstance(box, dict) else None
        center = (gate.get("background") or {}).get("protected_center")
        full = [(int(r["start_ms"]), int(r["end_ms"])) for r in state.get("layouts") or []
                if r.get("state") == "on" and r.get("mode") == "camera_full"]

        def at(t: int) -> list[dict[str, float]]:
            if any(a <= t < b for a, b in full):
                return [{k: float(center[k]) for k in ("x", "y", "w", "h")}] if isinstance(center, dict) else []
            return [box] if box else []

        return at

    @staticmethod
    def _composite(png: bytes, bg: bytes | None, width: int, height: int) -> bytes:
        from io import BytesIO

        from PIL import Image

        overlay = Image.open(BytesIO(png)).convert("RGBA").resize((width, height))
        base = (Image.open(BytesIO(bg)).convert("RGBA").resize((width, height)) if bg
                else Image.new("RGBA", (width, height), (0, 0, 0, 255)))
        out = BytesIO()
        Image.alpha_composite(base, overlay).convert("RGB").resize((width // 2, height // 2)).save(out, "JPEG", quality=80)
        return out.getvalue()

    async def _vision(self, rules: dict[str, dict[str, Any]], gate: dict[str, Any],
                      frames: list[tuple[str, int, bytes]], notes: dict[str, str]) -> dict[str, Any]:
        if "composition" not in rules:
            return {"looked": False}
        vcfg = gate.get("vision") or {}
        if not frames:
            notes["composition"] = "No overlay on screen to look at."
            return {"looked": False, "reason": "no_frames"}
        if not vcfg.get("enabled", True):
            notes["composition"] = "The vision pass is switched off in the gate settings."
            return {"looked": False, "reason": "disabled"}
        from agntspace.integrations.browser_vision import resolve_browser_vision_model

        model, why = resolve_browser_vision_model(self._router, str(vcfg.get("policy") or "local"))
        if model is None or self._llm is None:
            notes["composition"] = {
                "vision_local_unavailable": "Not looked at: the vision pass may use only a local vision model, "
                                            "and none is reachable.",
                "text_only": "Not looked at: the vision pass is set to send no frames.",
            }.get(why, "Not looked at: no vision model is available.")
            return {"looked": False, "reason": why if model is None else "no_llm"}
        if self._costs is not None:
            try:
                await self._costs.check_budget_or_raise()
            except Exception as exc:  # noqa: BLE001 — a budget refusal is a statement, not a crash
                if "Budget" in type(exc).__name__:
                    notes["composition"] = "Not looked at: the spending budget is used up."
                    return {"looked": False, "reason": "budget_exceeded"}
        from agntspace.llm.base import ImageContent

        prompt = _skill_text()
        if not prompt:
            notes["composition"] = "Not looked at: the vision instructions (video-quality SKILL.md) are missing."
            return {"looked": False, "reason": "no_instructions"}
        per = max(1, int(vcfg.get("max_frames_per_pass") or 6))
        passes = max(1, int(vcfg.get("max_passes") or 3))
        out: list[dict[str, Any]] = []
        used = 0
        for start in range(0, min(len(frames), per * passes), per):
            batch = frames[start:start + per]
            legend = "\n".join(f"Frame {k + 1}: overlay {item} at {t / 1000:.1f} s" for k, (item, t, _png) in enumerate(batch))
            images = [ImageContent(base64_data=__import__("base64").b64encode(png).decode("ascii"),
                                   media_type="image/jpeg") for _item, _t, png in batch]
            text = ""
            for attempt in range(2):
                try:
                    resp = await asyncio.wait_for(self._llm.complete_vision(
                        prompt=f"{prompt}\n\n{legend}", images=images, max_tokens=1500, temperature=0.1, model=model),
                        timeout=float(vcfg.get("timeout_s") or 120))
                    text = str(getattr(resp, "content", "") or "")
                    break
                except Exception as exc:  # noqa: BLE001 — a failed look is a statement, retried once
                    log.info("quality vision pass failed (attempt %d): %s", attempt + 1, exc)
                    await asyncio.sleep(2 * (attempt + 1))
            if not text:
                notes["composition"] = "Not looked at: the vision model did not answer."
                return {"looked": False, "reason": "vision_failed", "model": model, "passes": used}
            used += 1
            out += _parse_defects(text, batch, rules["composition"], int(vcfg.get("max_defects") or 12))
        return {"looked": True, "model": model, "passes": used, "findings": out[: int(vcfg.get("max_defects") or 12)]}


def _skill_text() -> str:
    """The vision pass's instructions: the body of video-quality's SKILL.md."""
    try:
        from agntspace.setup.init import _find_defaults_dir
        from agntspace.vault.reader import load_frontmatter

        path = _find_defaults_dir() / "skills" / "_meta" / _SKILL / "SKILL.md"
        return load_frontmatter(path.read_text(encoding="utf-8"))[1].strip()
    except (OSError, ValueError):
        return ""


def _parse_defects(text: str, batch: list[tuple[str, int, bytes]], rule: dict[str, Any], cap: int) -> list[dict[str, Any]]:
    """The vision model's located defects, validated: a known frame, a
    region inside the frame, a severity from the rulebook's vocabulary.
    Anything else is dropped, never guessed."""
    start, end = text.find("["), text.rfind("]")
    if start < 0 or end <= start:
        return []
    try:
        raw = json.loads(text[start:end + 1])
    except ValueError:
        return []
    out = []
    for d in raw if isinstance(raw, list) else []:
        if not isinstance(d, dict):
            continue
        try:
            k = int(d.get("frame")) - 1
        except (TypeError, ValueError):
            continue
        if not 0 <= k < len(batch):
            continue
        region = d.get("region")
        if isinstance(region, dict) and all(isinstance(region.get(c), (int, float)) for c in ("x", "y", "w", "h")):
            region = {c: max(0.0, min(1.0, float(region[c]))) for c in ("x", "y", "w", "h")}
        else:
            region = None
        detail = str(d.get("problem") or d.get("detail") or "").strip()[:300]
        if not detail:
            continue
        item, t, _png = batch[k]
        out.append({"rule": "composition", "severity": d.get("severity") if d.get("severity") in ("fail", "warn")
                    else rule["severity"], "item_id": item, "at_ms": t, "region": region, "detail": detail,
                    "params": {"looked_at": True}})
        if len(out) >= cap:
            break
    return out


def _dedupe(findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[Any, ...]] = set()
    out = []
    for f in sorted(findings, key=lambda f: (f.get("at_ms") or 0)):
        p = f.get("params") or {}
        key = (f["rule"], f.get("item_id"), p.get("text") or p.get("param") or p.get("key") or p.get("kind")
               or (f["detail"] if not f.get("item_id") else ""))
        if key in seen:
            continue
        seen.add(key)
        out.append(f)
    return out
