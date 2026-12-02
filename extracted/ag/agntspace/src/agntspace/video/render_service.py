"""The ``video_render`` job (VID1-02 spec 5): one FFmpeg pass from the original
sources to an MP4 in the project's ``output/videos/``, captions beside it, and
the verification gate before the render counts as done.

It shares VID1-01's job machinery: a row in ``video_jobs`` (``kind =
'render'``) with phase, progress and a cancel that really stops the FFmpeg
child (``VideoEditService._observe_active_process``), plus one row in
``video_renders``. A cancel or a failure leaves no partial file; a render that
fails verification keeps its file, labelled unverified, never offered as done.

The render runs after the person asked for it (the route checked
``render_video``), so its writes into the vault carry the trust reason
``video_render``: a pre-decided operation, like a work-queue retry (Rule 17
Tier B).
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agntspace.text.slug import ascii_slug
from agntspace.video import analysis, captions, render, verify
from agntspace.video.edit_config import load_edit_config
from agntspace.video.edit_list import NoTranscript
from agntspace.video.edit_times import Span, kept_ranges
from agntspace.video.process import run_ffmpeg

log = logging.getLogger(__name__)

__all__ = ["RenderRefused", "RenderService", "RENDER_PHASES"]

# arch:deterministic — the render's phase order; their weights are below and only shape the progress bar.
RENDER_PHASES = ("loudness", "overlays", "encode", "captions", "verify")
_WEIGHTS = {"loudness": 0.12, "overlays": 0.18, "encode": 0.60, "captions": 0.02,  # arch:deterministic — progress shares
            "verify": 0.08}
_TRUST = "video_render"  # arch:deterministic — the trust reason of the render's vault writes


class RenderRefused(Exception):
    def __init__(self, status: int, reason: str, detail: str, extra: dict[str, Any] | None = None) -> None:
        super().__init__(detail)
        self.status = status
        self.reason = reason
        self.detail = detail
        self.extra = extra or {}


class _Stop(Exception):
    """Cancelled by the person, or past the time limit."""


class _Fail(Exception):
    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


def _iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class RenderService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store

    def config(self) -> dict[str, Any]:
        return load_edit_config(getattr(self.svc, "_skills", None))

    # ── start, list, delete ───────────────────────────────────────────

    async def request(self, pid: str, revision: int | None = None) -> dict[str, Any]:
        project = await self.store.get_project(pid)
        if project is None:
            raise KeyError(pid)
        if await self.store.transcript_summary(pid) is None:
            raise NoTranscript(pid)
        if project["status"] != "ready":
            raise RenderRefused(409, "video_not_ready", "The recording is not prepared yet; it renders once preparing is done.")
        active = await self.store.active_job(pid, kind="render")
        if active is not None:
            raise RenderRefused(409, "render_running", "A render of this recording is already running.", {"job": active})
        if revision is None:
            head, _redo = await self.store.edit_pointers(pid)
            revision = int(head or 0)
        elif revision and await self.store.get_revision(pid, int(revision)) is None:
            raise RenderRefused(404, "render_unknown_revision", f"This recording has no edit revision {revision}.")
        job = await self.store.create_job(pid, kind="render")
        row = await self.store.create_render(pid=pid, revision=int(revision), job_id=job["id"])
        q = getattr(self.svc, "_work_queue", None)
        if q is not None:
            wq_id = await q.enqueue("video_render", {"job_id": job["id"]}, max_attempts=3, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return {"render": row, "job": await self.store.get_job(job["id"])}

    async def page(self, pid: str, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
        """Renders with their job (progress, phase, failure) — the route and
        the agent read this one helper."""
        page = await self.store.list_renders(pid, limit=limit, offset=offset)
        for row in page["items"]:
            row["job"] = await self.store.get_job(row["job_id"])
            row["files"] = {k: bool(p and p.is_file()) for k, p in self.paths(row).items()}
        return page

    def paths(self, row: dict[str, Any]) -> dict[str, Path | None]:
        if not row.get("logical_path"):
            return {"mp4": None, "srt": None, "vtt": None}
        from agntspace.projects.workspace import resolve_logical

        mp4 = resolve_logical(self.svc._paths, row["logical_path"])
        return {"mp4": mp4, "srt": mp4.with_suffix(".srt"), "vtt": mp4.with_suffix(".vtt")}

    async def delete(self, pid: str, rid: str) -> dict[str, Any]:
        """Move the render's files to the vault trash (Rule 30) and forget the
        row. A render still running is refused: cancel it first."""
        row = await self.store.get_render(rid)
        if row is None or row["video_project_id"] != pid:
            raise KeyError(rid)
        if row["status"] == "rendering":
            raise RenderRefused(409, "render_running", "This render is still running; cancel it first.")
        from agntspace.vault.file_ops import FileOpError, trash_managed_path

        project = await self.store.get_project(pid)
        root = Path(self.svc._paths.root_dir)
        within = self.svc._workspace.area_root(project["project"], "output").relative_to(root).as_posix()
        trashed = []
        for p in self.paths(row).values():
            if p is not None and p.is_file():
                try:
                    await asyncio.to_thread(trash_managed_path, root, p.relative_to(root).as_posix(), within=within)
                    trashed.append(p.name)
                except FileOpError as exc:
                    log.warning("could not trash %s: %s", p, exc)
        await self.store.delete_render(rid)
        return {"deleted": rid, "trashed": trashed}

    # ── the job ───────────────────────────────────────────────────────

    async def run(self, job_id: str) -> dict[str, Any]:
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "failed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        row = await self.store.render_for_job(job_id)
        project = await self.store.get_project(job["video_project_id"])
        if row is None or project is None:
            await self.store.update_job(job_id, status="failed", error_reason="render_failed",
                                        error_detail="The render or its project no longer exists.", finished_at=_iso())
            return {"ok": False, "reason": "render_missing"}
        if job["cancel_requested"]:
            await self._cancelled(job_id, row["id"])
            return {"ok": True, "status": "cancelled"}
        await self.store.update_job(job_id, status="running", started_at=job.get("started_at") or _iso(),
                                    error_reason=None, error_detail=None)
        run = _RenderRun(self, job_id, project, row)
        try:
            result = await run.execute()
        except _Stop:
            run.cleanup()
            if run.timed_out:
                return await self._failed(job_id, row, project, "render_failed",
                                          "Rendering took longer than the ceiling for a recording of this length.")
            await self._cancelled(job_id, row["id"])
            self.svc._emit("system", "video_render_cancelled", f"The render of {project['title']} was stopped",
                           {"project": project["id"], "render": row["id"]})
            return {"ok": True, "status": "cancelled"}
        except _Fail as exc:
            run.cleanup()
            return await self._failed(job_id, row, project, exc.reason, exc.detail)
        except Exception as exc:  # noqa: BLE001 — anything else is a failed render the person can retry
            log.exception("video render %s failed in %s", job_id, run.phase)
            run.cleanup()
            return await self._failed(job_id, row, project, "render_failed", f"{type(exc).__name__}: {exc}")
        finally:
            self.svc._observe_active_process(job_id, None)

        check = result["verification"]
        status = "verified" if check["ok"] else "failed"
        await self.store.update_render(row["id"], status=status, verification=check, duration_ms=result["duration_ms"],
                                       logical_path=result["logical_path"])
        if check["ok"]:
            await self.store.update_job(job_id, status="completed", phase=None, progress=1.0, finished_at=_iso())
            self.svc._emit("system", "video_render_verified", f"The render of {project['title']} is ready and verified",
                           {"project": project["id"], "render": row["id"], "revision": row["revision"],
                            "duration_ms": result["duration_ms"], "path": result["logical_path"]})
        else:
            failed = next(c for c in check["checks"] if not c["ok"])
            await self.store.update_job(job_id, status="failed", error_reason=failed["reason"],
                                        error_detail=failed["detail"][:2000], finished_at=_iso())
            self.svc._emit("system", "video_render_failed", f"The render of {project['title']} did not pass {failed['check']}",
                           {"project": project["id"], "render": row["id"], "reason": failed["reason"], "detail": failed["detail"][:500]})
        return {"ok": check["ok"], "status": status, "render": row["id"]}

    async def _cancelled(self, job_id: str, rid: str) -> None:
        await self.store.update_job(job_id, status="cancelled", finished_at=_iso())
        await self.store.update_render(rid, status="cancelled")

    async def _failed(self, job_id: str, row: dict[str, Any], project: dict[str, Any], reason: str, detail: str) -> dict[str, Any]:
        await self.store.update_job(job_id, status="failed", error_reason=reason, error_detail=detail[:2000], finished_at=_iso())
        await self.store.update_render(row["id"], status="failed")
        self.svc._emit("system", "video_render_failed", f"The render of {project['title']} failed: {reason}",
                       {"project": project["id"], "render": row["id"], "reason": reason, "detail": detail[:500]})
        return {"ok": False, "status": "failed", "reason": reason}


class _RenderRun:
    def __init__(self, owner: RenderService, job_id: str, project: dict[str, Any], row: dict[str, Any]) -> None:
        self.owner = owner
        self.svc = owner.svc
        self.store = owner.store
        self.job_id = job_id
        self.project = project
        self.row = row
        cfg = owner.config()
        self.rcfg = cfg.get("render") or {}
        self.ccfg = cfg.get("captions") or {}
        self.vcfg = cfg.get("verify") or {}
        ing = self.svc.config().get("ingest") or {}
        self.poll = float(ing.get("cancel_poll_seconds") or 0.5)
        self.write_interval = float(ing.get("progress_write_interval_seconds") or 1.0)
        self.phase = RENDER_PHASES[0]
        self.done = 0.0
        self._last = 0.0
        self.deadline = float("inf")
        self.timed_out = False
        self.partials: list[Path] = []

    # progress / cancel --------------------------------------------------

    async def progress(self, fraction: float, *, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self._last < self.write_interval:
            return
        self._last = now
        value = self.done + _WEIGHTS[self.phase] * max(0.0, min(1.0, fraction))
        await self.store.update_job(self.job_id, phase=self.phase, progress=round(min(value, 0.999), 4))

    async def cancelled(self) -> bool:
        if time.monotonic() > self.deadline:
            self.timed_out = True
            return True
        return await self.store.cancel_requested(self.job_id)

    async def enter(self, phase: str) -> None:
        if self.phase != phase:
            self.done += _WEIGHTS[self.phase]
        self.phase = phase
        if await self.cancelled():
            raise _Stop()
        await self.progress(0.0, force=True)

    async def ff(self, argv: list[str], *, duration_s: float | None, stderr_lines: int | None = 60,
                 capture_stdout: bool = False) -> Any:
        res = await run_ffmpeg(argv, duration_s=duration_s, on_progress=self.progress if duration_s else None,
                               cancelled=self.cancelled, poll_seconds=self.poll, stderr_lines=stderr_lines,
                               capture_stdout=capture_stdout,
                               process_observer=lambda p: self.svc._observe_active_process(self.job_id, p))
        if res.cancelled:
            raise _Stop()
        return res

    def cleanup(self) -> None:
        for p in self.partials:
            try:
                p.unlink(missing_ok=True)
            except OSError:
                pass

    # the run -------------------------------------------------------------

    async def execute(self) -> dict[str, Any]:
        from agntspace.infra.ffmpeg import resolve

        status = await asyncio.to_thread(resolve)
        if not status.get("ok"):
            raise _Fail(str(status.get("reason") or "ffmpeg_missing"), str(status.get("detail") or ""))
        ff, fp = str(status["ffmpeg"]), str(status["ffprobe"])
        encoders = dict(status.get("encoders") or {})

        pid = self.project["id"]
        basis = await self.svc.edit_list.render_basis(pid, self.row["revision"])
        fps = int(self.rcfg.get("frame_rate") or 30)
        total_frames = int(math.floor(basis["duration_ms"] * fps / 1000))
        ranges = render.frame_align(basis["kept"], fps, total_frames)
        if not ranges:
            raise _Fail("render_failed", "The edit removes the whole recording; there is nothing to render.")
        rendered = render.frames_to_spans(ranges, fps)
        expected_ms = round(sum(r.frames for r in ranges) * 1000 / fps)
        cut_spans = kept_ranges(rendered, basis["duration_ms"])  # the gaps between kept ranges: the cuts really made
        ing = self.svc.config().get("ingest") or {}
        factor = float(self.rcfg.get("wall_clock_factor") or ing.get("wall_clock_factor") or 4.0)
        floor = float(self.rcfg.get("wall_clock_floor_seconds") or ing.get("wall_clock_floor_seconds") or 1800)
        self.deadline = time.monotonic() + factor * basis["duration_ms"] / 1000 + floor

        sources = {s["role"]: s for s in await self.store.sources(pid)}
        layout = self.project["layout"]
        roles = ("screen", "camera") if layout == "two_files" else ("combined",)
        inputs: list[str] = []
        for role in roles:
            if role not in sources:
                raise _Fail("render_failed", f"The {role} recording is missing.")
            path = self.svc.source_path(sources[role])
            if not path.is_file():
                raise _Fail("render_failed", f"The {role} recording is not on disk any more ({sources[role]['original_name']}).")
            inputs += ["-i", str(path)]
        screen_probe = (sources[roles[0]].get("probe") or {})
        size = (int(screen_probe.get("width") or 1920), int(screen_probe.get("height") or 1080))
        graph_args = {
            "layout": layout, "ranges": ranges, "fps": fps, "crossfade_ms": int(self.rcfg.get("crossfade_ms") or 0),
            "sync_offset_ms": int(self.project.get("sync_offset_ms") or 0), "screen_size": size,
            "camera_box": self.project.get("camera_box") or self.rcfg.get("camera_box"),
            "corner_radius_ratio": float(self.rcfg.get("corner_radius_ratio") or 0.12),
        }
        fx_plan, camera_full, fx_skipped = self._effect_plan(basis, rendered)
        expected_s = expected_ms / 1000

        # 1. loudness, measured on the edited sound alone
        await self.enter("loudness")
        g1 = render.build_filter(**graph_args, video=False, loudnorm=render.loudnorm_measure(self.rcfg))
        res = await self.ff([ff, "-hide_banner", "-nostats", *inputs, "-filter_complex", g1, "-map", "[aout]", "-f", "null", "-"],
                            duration_s=expected_s, stderr_lines=None)
        if res.returncode != 0:
            raise _Fail("render_failed", res.stderr_tail[-800:])
        measured = render.parse_loudnorm(res.stderr_tail)

        # 2. the overlays, each drawn once to a transparent clip (VID1-03)
        await self.enter("overlays")
        plan, skipped = self._overlay_plan(basis, rendered, fps)
        overlay_inputs: list[str] = []
        overlay_specs: list[tuple[int, int]] = []
        for k, item in enumerate(plan):
            clip = await self._overlay_clip(item, ff=ff, encoders=encoders, fps=fps)
            item["clip"] = clip
            overlay_inputs += ["-i", str(clip)]
            overlay_specs.append((len(roles) + k, item["start_ms"]))
            await self.progress((k + 1) / max(1, len(plan)), force=True)

        # 3. the one encode pass
        await self.enter("encode")
        title = ascii_slug(self.project.get("title") or "recording", max_len=60, empty_fallback="recording")
        name = f"{title}-r{self.row['revision']}-{self.row['id'][-6:]}.mp4"
        logical = f"projects/{self.project['project']}/output/videos/{name}"
        final = self._authorize(logical)
        tmp = final.with_name(f".{final.stem}.part.mp4")
        self.partials.append(tmp)
        g2 = render.build_filter(**graph_args, video=True, loudnorm=render.loudnorm_apply(self.rcfg, measured),
                                 overlays=overlay_specs, out_size=size, effects=fx_plan, camera_full=camera_full,
                                 effect_style=self._effect_style())
        order = (["h264_nvenc"] if encoders.get("h264_nvenc") else []) + ["libx264"]
        last = ""
        for enc in order:
            argv = [ff, "-hide_banner", "-y", *inputs, *overlay_inputs, "-filter_complex", g2,
                    "-map", "[vout]", "-map", "[aout]",
                    *render.encoder_args(enc, self.rcfg), "-pix_fmt", "yuv420p", "-r", str(fps),
                    "-c:a", "aac", "-b:a", str(self.rcfg.get("audio_bitrate") or "192k"), "-ar", str(render.AUDIO_RATE),
                    "-movflags", "+faststart", str(tmp)]
            res = await self.ff(argv, duration_s=expected_s)
            if res.returncode == 0 and tmp.is_file():
                break
            tmp.unlink(missing_ok=True)
            last = res.stderr_tail[-800:]
            log.info("render encoder %s failed; trying the next one", enc)
        else:
            raise _Fail("render_failed", last or "No encoder could write the video.")

        # 4. captions beside it, from the kept words in output time
        await self.enter("captions")
        cues = captions.build_cues(basis["words"], rendered, self.ccfg)
        caption_files = []
        for ext, text in ((".srt", captions.to_srt(cues)), (".vtt", captions.to_vtt(cues))):
            cpath = self._authorize(logical[:-4] + ext)
            ctmp = cpath.with_name(f".{cpath.name}.part")
            self.partials.append(ctmp)
            await asyncio.to_thread(ctmp.write_text, text, encoding="utf-8")
            caption_files.append((ctmp, cpath, logical[:-4] + ext))
        os.replace(tmp, final)
        self._note(logical, final)
        for ctmp, cpath, clog in caption_files:
            os.replace(ctmp, cpath)
            self._note(clog, cpath)

        # 5. the verification gate
        await self.enter("verify")
        check = await self._verify(ff, fp, final, fps=fps, expected_ms=expected_ms, cut_spans=cut_spans,
                                   rendered=rendered, words=basis["words"], cues=cues, sources=sources,
                                   overlays=plan, size=size, blurs=_blurs_to_check(fx_plan))
        video_ms, _audio = check.pop("_durations")
        check["overlays"] = [{k: item[k] for k in ("id", "template", "start_ms", "end_ms", "words")} for item in plan]
        check["overlays_skipped"] = skipped
        check["effects"] = [{k: e[k] for k in ("id", "type", "start_ms", "end_ms", "words")} for e in fx_plan]
        check["effects_skipped"] = fx_skipped
        check["camera_full"] = [{"start_s": a, "end_s": b} for a, b in camera_full]
        from agntspace.video.privacy import PrivacyReviewService

        review = await PrivacyReviewService(self.svc).state(pid)
        # What was known about the screen when this was rendered (spec 7):
        # recorded, never blocking; the Render button asks first.
        check["privacy"] = {"state": review["state"], "counts": review["counts"]}
        return {"verification": check, "duration_ms": video_ms, "logical_path": logical}

    # effects and layouts (VID1-16) ----------------------------------------

    def _effect_plan(self, basis: dict[str, Any], rendered: list[Span]) -> tuple[
            list[dict[str, Any]], list[tuple[float, float]], list[dict[str, Any]]]:
        """The effects to draw, each with its window in source seconds (``a``,
        ``b``) for the graph and in output ms for the checks; the camera-full
        windows; and the effects not drawn, each with its reason."""
        from agntspace.video.effects import effect_windows, hidden_by_layout, layout_windows

        doc = basis["document"]
        words = basis["words"]
        rules = self.svc.edit_list.effect_rules()
        lay_doc = [lay for lay in (doc.get("layouts") or []) if lay.get("status") == "applied"]
        lay_rows = layout_windows(lay_doc, words, rendered)
        camera_full = [(r["src_start_ms"] / 1000, r["src_end_ms"] / 1000) for r in lay_rows if r["state"] == "on"]
        plan: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []
        applied = [e for e in (doc.get("effects") or []) if e.get("status") == "applied"]
        for ef, win in zip(applied, effect_windows(applied, words, rendered, rules), strict=True):
            base = {"id": ef["id"], "type": ef["type"], "words": win["words"]}
            if win["state"] != "on":
                skipped.append({**base, "reason": "video_overlay_off_edit"})
                continue
            if hidden_by_layout(win, lay_rows):
                skipped.append({**base, "reason": "hidden_by_layout"})
                continue
            plan.append({**base, "region": ef["region"], "params": ef.get("params") or {},
                         "a": win["src_start_ms"] / 1000, "b": win["src_end_ms"] / 1000,
                         "start_ms": win["start_ms"], "end_ms": win["end_ms"]})
        return plan, camera_full, skipped

    def _effect_style(self) -> dict[str, Any]:
        from agntspace.video import brand_kit

        rules = self.svc.edit_list.effect_rules()
        root = getattr(self.svc._paths, "root_dir", None) if self.svc._paths is not None else None
        accent = str((brand_kit.load(root).get("colors") or {}).get("accent") or "white")
        if accent.startswith("#"):
            accent = "0x" + accent[1:]
        return {"accent": accent, "border_px": rules.get("magnify_border_px"), "margin": rules.get("magnify_margin")}

    async def _blur_checks(self, ff: str, out: Path, blurs: list[dict[str, Any]],
                           size: tuple[int, int]) -> list[dict[str, Any]]:
        """For each blur (up to the YAML cap): the region's detail in the
        output at the window's midpoint."""
        results = []
        w, h = size
        for item in blurs[: int(self.vcfg.get("overlay_checks_max") or 12)]:
            mid = (item["start_ms"] + item["end_ms"]) // 2
            if item.get("under_zoom"):
                # A zoom moves the region in the frame; measuring the original
                # place would judge the wrong pixels either way.
                results.append({"id": item["id"], "words": item["words"], "at_ms": mid, "skipped": "under_zoom"})
                continue
            r = item["region"]
            bw, bh = max(2, int(r["w"] * w) // 2 * 2), max(2, int(r["h"] * h) // 2 * 2)
            x, y = int(r["x"] * w), int(r["y"] * h)
            # Sample inside the region, away from its edges (the blur's halo).
            mx, my = bw // 6, bh // 6
            cw, ch = max(2, bw - 2 * mx), max(2, bh - 2 * my)
            gray = await asyncio.to_thread(self._raw_frame, [
                ff, "-hide_banner", "-loglevel", "error", "-ss", f"{mid / 1000:.3f}", "-i", str(out),
                "-frames:v", "1", "-vf", f"scale={w}:{h},crop={cw}:{ch}:{x + mx}:{y + my}",
                "-f", "rawvideo", "-pix_fmt", "gray", "-"])
            results.append({"id": item["id"], "words": item["words"], "at_ms": mid,
                            "detail": round(verify.detail_level(gray, cw), 2)})
        return results

    # overlays ---------------------------------------------------------------

    def _overlay_plan(self, basis: dict[str, Any], rendered: list[Span], fps: int) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """The overlays to draw, each with its window on THIS render's frame
        grid and its linted composition; and the ones that will not be drawn,
        each with the reason (never dropped silently)."""
        from agntspace.video import brand_kit, composition, overlay_times
        from agntspace.video.templates import TemplateParamError, validate_params

        applied = [o for o in (basis["document"].get("overlays") or []) if o.get("status") == "applied"]
        if not applied:
            return [], []
        templates = self.svc.edit_list.templates()
        root = getattr(self.svc._paths, "root_dir", None) if self.svc._paths is not None else None
        kit = brand_kit.load(root)
        lint_cfg = composition.lint_config(getattr(self.svc, "_skills", None))
        canvas = kit.get("canvas") or {}
        width, height = int(canvas.get("width") or 1920), int(canvas.get("height") or 1080)
        lang = (basis.get("transcript") or {}).get("language") or "en"
        windows = overlay_times.overlay_windows(applied, basis["words"], rendered, templates)
        plan: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []
        for ov, win in zip(applied, windows, strict=True):
            base = {"id": ov["id"], "template": ov["template"], "words": win["words"]}
            if win["state"] != "on":
                skipped.append({**base, "reason": "video_overlay_off_edit"})
                continue
            spec = templates.get(ov["template"])
            if spec is None:
                skipped.append({**base, "reason": "video_overlay_bad_template"})
                continue
            try:
                params = validate_params(spec, ov.get("params"))
            except TemplateParamError as exc:
                skipped.append({**base, "reason": "video_overlay_bad_params", "detail": exc.detail})
                continue
            fragment, _extra = composition.fill(spec, params)
            problems = composition.lint(fragment, kit, lint_cfg)
            if problems:
                skipped.append({**base, "reason": "video_overlay_lint_failed", "detail": problems[0]["detail"]})
                continue
            duration = int(win["end_ms"]) - int(win["start_ms"])
            seed = composition.overlay_seed(ov["id"])
            document = composition.build(spec, params, kit, duration_ms=duration, fps=fps, lang=lang, seed=seed)
            plan.append({**base, "start_ms": int(win["start_ms"]), "end_ms": int(win["end_ms"]),
                         "duration_ms": duration, "document": document, "width": width, "height": height,
                         "key": composition.composition_hash(document, width=width, height=height, fps=fps)})
        return plan, skipped

    async def _overlay_clip(self, item: dict[str, Any], *, ff: str, encoders: dict[str, bool], fps: int) -> Path:
        """The transparent clip for one overlay, from the cache when the same
        composition was drawn before (a re-cut moves it, it does not redraw it)."""
        from agntspace.video import render_html

        ocfg = getattr(self, "_ocfg", None) or self.owner.config().get("overlays") or {}
        folder = self.svc.cache_dir(self.project["id"]) / "overlays"
        out = folder / f"{item['key']}.mov"
        if out.is_file():
            os.utime(out)
            return out
        try:
            encoder = render_html.pick_encoder(ocfg, encoders)
            await render_html.render_clip(
                item["document"], out=out, width=item["width"], height=item["height"], fps=fps,
                duration_ms=item["duration_ms"], ffmpeg=ff, encoder=encoder,
                workers=int(ocfg.get("render_workers") or 4),
                timeout_s=float(ocfg.get("per_overlay_timeout_seconds") or 300),
                cancelled=self.cancelled, poll=self.poll,
                observe=lambda p: self.svc._observe_active_process(self.job_id, p))
        except render_html.OverlayCancelled:
            raise _Stop() from None
        except render_html.OverlayRenderError as exc:
            raise _Fail("render_overlay_failed",
                        f"The {item['template']} overlay on “{item['words']}” could not be drawn: {exc.detail}") from None
        self._evict_overlay_clips(folder, keep=int(ocfg.get("cache_keep") or 60), protect=out)
        return out

    @staticmethod
    def _evict_overlay_clips(folder: Path, *, keep: int, protect: Path) -> None:
        clips = sorted((p for p in folder.glob("*.mov") if p != protect), key=lambda p: p.stat().st_mtime, reverse=True)
        for old in clips[max(0, keep - 1):]:
            try:
                old.unlink()
            except OSError:
                pass

    @staticmethod
    def _raw_frame(argv: list[str]) -> bytes:
        import subprocess

        from agntspace.infra.process_flags import no_window_kwargs

        res = subprocess.run(argv, capture_output=True, timeout=60, check=False, **no_window_kwargs())
        return res.stdout if res.returncode == 0 else b""

    async def _overlay_checks(self, ff: str, out: Path, plan: list[dict[str, Any]], size: tuple[int, int]) -> list[dict[str, Any]]:
        """For each drawn overlay (up to the YAML cap): the output frame and the
        overlay's own frame at its midpoint, compared where the overlay is opaque."""
        w, h = 320, 180
        results = []
        for item in plan[: int(self.vcfg.get("overlay_checks_max") or 12)]:
            mid = (item["start_ms"] + item["end_ms"]) // 2
            scale = f"scale={w}:{h}"
            out_rgb = await asyncio.to_thread(self._raw_frame, [
                ff, "-hide_banner", "-loglevel", "error", "-ss", f"{mid / 1000:.3f}", "-i", str(out),
                "-frames:v", "1", "-vf", scale, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"])
            ov_rgba = await asyncio.to_thread(self._raw_frame, [
                ff, "-hide_banner", "-loglevel", "error", "-ss", f"{(mid - item['start_ms']) / 1000:.3f}",
                "-i", str(item["clip"]), "-frames:v", "1", "-vf", f"scale={size[0]}:{size[1]},{scale}",
                "-f", "rawvideo", "-pix_fmt", "rgba", "-"])
            opaque, diff = verify.frame_match(out_rgb, ov_rgba)
            results.append({"id": item["id"], "template": item["template"], "words": item["words"], "at_ms": mid,
                             "opaque": opaque, "mean_diff": round(diff, 1)})
        return results

    def _authorize(self, logical: str) -> Path:
        writer = getattr(self.svc, "_writer", None)
        if writer is not None:
            return writer.authorize_stream(logical, trust_reason=_TRUST)
        from agntspace.projects.workspace import resolve_logical

        path = resolve_logical(self.svc._paths, logical)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    def _note(self, logical: str, path: Path) -> None:
        writer = getattr(self.svc, "_writer", None)
        if writer is not None:
            writer.note_stream_written(logical, path.stat().st_size)

    async def _verify(self, ff: str, fp: str, out: Path, *, fps: int, expected_ms: int, cut_spans: list[Span],
                      rendered: list[Span], words: list[dict[str, Any]], cues: list[captions.Cue],
                      sources: dict[str, Any], overlays: list[dict[str, Any]] | None = None,
                      blurs: list[dict[str, Any]] | None = None,
                      size: tuple[int, int] = (1920, 1080)) -> dict[str, Any]:
        frames = int(self.vcfg.get("frame_tolerance") or 1)
        res = await self.ff([fp, "-v", "error", "-show_streams", "-of", "json", str(out)], duration_s=None,
                            capture_stdout=True)
        try:
            probe = json.loads(res.stdout or "{}")
        except ValueError:
            probe = {}
        video_ms, audio_ms = verify.parse_stream_durations(probe)
        max_black = float(self.vcfg.get("max_black_s") or 1.0)
        max_silence = float(self.vcfg.get("max_silence_s") or 2.5)
        res = await self.ff([ff, "-hide_banner", "-nostats", "-i", str(out),
                             "-vf", f"blackdetect=d={max_black}:pix_th={float(self.vcfg.get('black_pixel_threshold') or 0.10)}",
                             "-af", f"silencedetect=noise={float(self.vcfg.get('silence_noise_db') or -50)}dB:d={max_silence}",
                             "-f", "null", "-"], duration_s=None, stderr_lines=None)
        black = verify.parse_black(res.stderr_tail)
        silent = analysis.parse_silences(res.stderr_tail, duration_s=(video_ms or expected_ms) / 1000)
        pid = self.project["id"]
        explained_silent = _map_spans([(s["start_ms"], s["end_ms"]) for s in await self.store.silences(pid)], rendered)
        explained_black: list[tuple[int, int]] = []
        if any(b - a > max_black * 1000 for a, b in black):
            explained_black = _map_spans(await self._source_black(ff, sources, max_black), rendered)
        checks = [
            verify.check_duration(video_ms, expected_ms, fps, frames),
            verify.check_streams(video_ms, audio_ms, fps, frames),
            verify.check_word_split(cut_spans, words),
            verify.check_captions(cues, video_ms or expected_ms, fps),
            verify.check_gaps(black, silent, explained_black=explained_black, explained_silent=explained_silent,
                              max_black_ms=int(max_black * 1000), max_silence_ms=int(max_silence * 1000)),
        ]
        if overlays:
            placed = await self._overlay_checks(ff, out, overlays, size)
            checks.append(verify.check_overlays(placed, max_mean_diff=float(self.vcfg.get("overlay_max_mean_diff") or 40)))
        if blurs:
            measured = await self._blur_checks(ff, out, blurs, size)
            rules = self.svc.edit_list.effect_rules()
            checks.append(verify.check_blurs(measured, max_detail=float(rules.get("blur_max_detail") or 3.0)))
        out_v = verify.verdict(checks)
        out_v["expected_ms"] = expected_ms
        out_v["_durations"] = (video_ms, audio_ms)
        return out_v

    async def _source_black(self, ff: str, sources: dict[str, Any], max_black: float) -> list[tuple[int, int]]:
        """Black stretches of the picture the output is built on (in speech
        time), read from the preview copy: only run when the output has one."""
        main = "screen" if self.project["layout"] == "two_files" else "combined"
        src = sources.get(main)
        if src is None:
            return []
        path = self.svc.proxy_path(self.project["id"], src)
        if not path.is_file():
            path = self.svc.source_path(src)
        res = await self.ff([ff, "-hide_banner", "-nostats", "-i", str(path), "-vf",
                             f"blackdetect=d={max_black}:pix_th={float(self.vcfg.get('black_pixel_threshold') or 0.10)}",
                             "-an", "-f", "null", "-"], duration_s=None, stderr_lines=None)
        off = int(self.project.get("sync_offset_ms") or 0) if main == "screen" else 0
        return [(a + off, b + off) for a, b in verify.parse_black(res.stderr_tail)]


def _blurs_to_check(plan: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The blurs in ``plan``, each marked ``under_zoom`` when a zoom's window
    overlaps it in the output."""
    zooms = [e for e in plan if e["type"] == "zoom"]
    out = []
    for e in plan:
        if e["type"] != "blur":
            continue
        under = any(z["start_ms"] < e["end_ms"] and e["start_ms"] < z["end_ms"] for z in zooms)
        out.append({**e, "under_zoom": under})
    return out


def _map_spans(spans: list[tuple[int, int]], kept: list[Span]) -> list[tuple[int, int]]:
    """Source-time spans clipped to the kept ranges, in output time."""
    out: list[tuple[int, int]] = []
    offset = 0
    for k in kept:
        for a, b in spans:
            lo, hi = max(a, k.start_ms), min(b, k.end_ms)
            if hi > lo:
                out.append((offset + lo - k.start_ms, offset + hi - k.start_ms))
        offset += k.length_ms
    return sorted(out)

