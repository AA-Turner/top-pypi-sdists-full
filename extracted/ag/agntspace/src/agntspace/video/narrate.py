"""Video without a camera (VID1-13): script, narration, full-screen scenes,
through the same edit model and gate.

* A ``video_narrate`` job reads the project's latest script, speaks each beat
  with the Videos module's narration chain (``video/tts.py``, the same
  providers, voices and cloud-cost reservation), joins the clips with a pause
  between beats, and lays them over a background in the brand kit's colour
  at the kit's canvas size.
* That file becomes the project's recording through the same import as an
  uploaded one (``receive_upload``) and is prepared by the same ingest, so
  the transcript, cuts, visuals, the quality gate and the render all work as
  for a camera recording. Nothing else knows there was no camera.
* The visuals draft is told (``camera: false``) and gets the script's beats,
  so it turns each beat's ``visual`` into a full-screen scene.
* A voice that cannot be made fails the job with a reason and a remedy
  (Rule 26); nothing half-made becomes the recording.
"""

from __future__ import annotations

import asyncio
import logging
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from agntspace.infra.process_flags import no_window_kwargs

log = logging.getLogger(__name__)

__all__ = ["NARRATION_PREFIX", "NarrateError", "NarrateService", "is_narrated"]

NARRATION_PREFIX = "narration-"  # arch:deterministic — the file name that marks a recording made from a script
_JOB = "narrate"


def is_narrated(source: dict[str, Any] | None) -> bool:
    return bool(source) and str(source.get("original_name") or "").startswith(NARRATION_PREFIX)


class NarrateError(RuntimeError):
    def __init__(self, reason: str, detail: str) -> None:
        super().__init__(detail)
        self.reason = reason
        self.detail = detail


class NarrateService:
    def __init__(self, svc: Any) -> None:
        self.svc = svc
        self.store = svc.store

    def cfg(self) -> dict[str, Any]:
        block = self.svc.edit_list.config().get("narration")
        return block if isinstance(block, dict) else {}

    async def request(self, pid: str) -> dict[str, Any]:
        from agntspace.video.script import ScriptError, ScriptService

        project = await self.store.get_project(pid)
        if project is None:
            raise ScriptError("video_narrate_unknown_project", f"No video project {pid!r}.", 404)
        if project["layout"] != "one_file":
            raise ScriptError("video_narrate_layout", "A narrated video is a one-file project.", 409)
        script = await ScriptService(self.svc).latest(pid)
        if script is None or not script["beats"]:
            raise ScriptError("video_narrate_no_script", "Write or draft a script first; the narration reads it.", 409)
        existing = await self.store.get_source(pid, "combined")
        if existing is not None and not is_narrated(existing):
            raise ScriptError("video_narrate_has_recording",
                              "This project already has a camera recording; narration would replace it.", 409)
        active = await self.store.active_job(pid, kind=_JOB)
        if active is not None:
            return active
        job = await self.store.create_job(pid, kind=_JOB)
        queue = getattr(self.svc, "_work_queue", None)
        if queue is not None:
            wq_id = await queue.enqueue("video_narrate", {"job_id": job["id"]}, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return await self.store.get_job(job["id"])  # type: ignore[return-value]

    async def _duration(self, fp: str, path: Path) -> float:
        """A clip's length in seconds, measured with ffprobe."""
        if not fp:
            raise RuntimeError("ffprobe is not available to measure the narration.")
        res = await asyncio.to_thread(
            subprocess.run, [fp, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1",
                             str(path)], capture_output=True, timeout=60, check=False, **no_window_kwargs())
        try:
            return float(res.stdout.decode().strip())
        except ValueError as exc:
            raise RuntimeError(f"Could not measure the narration clip {path.name}.") from exc

    async def run(self, job_id: str) -> dict[str, Any]:
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        pid = job["video_project_id"]
        await self.store.update_job(job_id, status="running", phase="narrate", progress=0.05)
        work = Path(tempfile.mkdtemp(prefix="agnt-narrate-"))
        try:
            out = await self._run(job_id, pid, work)
        except NarrateError as exc:
            await self.store.update_job(job_id, status="failed", error_reason=exc.reason, error_detail=exc.detail[:2000])
            self.svc._emit("system", "video_narrate_failed", "The narration could not be made",
                           {"project": pid, "reason": exc.reason})
            return {"ok": False, "reason": exc.reason}
        except Exception as exc:
            await self.store.update_job(job_id, status="failed", error_reason="video_narrate_failed",
                                        error_detail=f"{type(exc).__name__}: {exc}"[:2000])
            raise
        finally:
            shutil.rmtree(work, ignore_errors=True)
        await self.store.update_job(job_id, status="completed", phase=None, progress=1.0)
        self.svc._emit("system", "video_narrated", "Made the narrated recording from the script",
                       {"project": pid, **out})
        return {"ok": True, **out}

    async def _run(self, job_id: str, pid: str, work: Path) -> dict[str, Any]:
        from agntspace.infra.ffmpeg import resolve
        from agntspace.video import brand_kit
        from agntspace.video.script import ScriptService
        from agntspace.video.tts import TTSProviderUnavailable, synthesize_scene

        cfg = self.cfg()
        status = resolve()
        if not status.get("ok"):
            raise RuntimeError(f"FFmpeg is not usable: {status.get('reason')}")
        ff = str(status["ffmpeg"])
        script = await ScriptService(self.svc).latest(pid)
        if script is None or not script["beats"]:
            raise NarrateError("video_narrate_no_script", "The script is gone; write or draft one first.")
        clips: list[Path] = []
        for i, beat in enumerate(script["beats"]):
            try:
                res = await synthesize_scene(f"beat-{i:03d}", beat["narration"], voice=str(cfg.get("voice") or "liam"),
                                             rate=str(cfg.get("rate") or "-5%"), output_dir=work,
                                             skill_loader=getattr(self.svc, "_skills", None))
            except TTSProviderUnavailable as exc:
                raise NarrateError("video_narrate_no_voice", f"No voice could read beat {i + 1}: {exc}") from exc
            if res.provider_used != "empty" and res.path and Path(res.path).is_file():
                clips.append(Path(res.path))
            await self.store.update_job(job_id, progress=0.05 + 0.6 * (i + 1) / len(script["beats"]))
        if not clips:
            raise NarrateError("video_narrate_no_voice", "No beat produced any speech.")
        kit = brand_kit.load(getattr(self.svc._paths, "root_dir", None) if self.svc._paths is not None else None)
        canvas = kit.get("canvas") or {}
        width, height = int(canvas.get("width") or 1920), int(canvas.get("height") or 1080)
        colour = str(cfg.get("background") or (kit.get("colors") or {}).get("contrast_text") or "#111827")
        fps = int((self.svc.edit_list.config().get("render") or {}).get("frame_rate") or 30)
        gap = max(0, int(cfg.get("gap_ms") or 400)) / 1000
        out = work / f"{NARRATION_PREFIX}{pid}.mp4"
        argv = [ff, "-hide_banner", "-loglevel", "error", "-y"]
        for c in clips:
            argv += ["-i", str(c)]
        pads = "".join(f"[{i}:a]aresample=48000,apad=pad_dur={gap}[a{i}];" for i in range(len(clips)))
        joins = "".join(f"[a{i}]" for i in range(len(clips)))
        # The background lasts exactly as long as the speech. An endless
        # colour source stopped by -shortest hangs some FFmpeg builds when the
        # streams come from one filter graph (measured on Linux CI), so the
        # length is measured first and given to the source.
        total = sum([await self._duration(str(status.get("ffprobe") or ""), c) for c in clips]) + gap * len(clips)
        if total <= 0:
            raise NarrateError("video_narrate_no_voice", "The narration clips have no length.")
        graph = (f"{pads}{joins}concat=n={len(clips)}:v=0:a=1[aout];"
                 f"color=c={colour.replace('#', '0x')}:s={width}x{height}:r={fps}:d={total:.3f}[vout]")
        argv += ["-filter_complex", graph, "-map", "[vout]", "-map", "[aout]", "-shortest", "-t", f"{total:.3f}",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast", "-c:a", "aac", "-b:a", "160k", str(out)]
        res = await asyncio.to_thread(subprocess.run, argv, capture_output=True, timeout=120 + int(total * 6),
                                      check=False, **no_window_kwargs())
        if res.returncode != 0 or not out.is_file():
            raise RuntimeError(f"Joining the narration failed: {res.stderr.decode(errors='replace')[-600:]}")
        project = await self.store.get_project(pid)
        size = out.stat().st_size

        async def chunks():  # noqa: ANN202
            with open(out, "rb") as fh:
                while True:
                    block = await asyncio.to_thread(fh.read, 1 << 20)
                    if not block:
                        return
                    yield block

        source = await self.svc.receive_upload(project, "combined", out.name, chunks(), declared_size=size,
                                               replace=True, trust_reason="video_narrate")
        ingest = await self.svc.start_ingest(pid)
        return {"source": source["id"] if isinstance(source, dict) and "id" in source else None,
                "ingest_job": ingest.get("id") if isinstance(ingest, dict) else None, "beats": len(clips)}
