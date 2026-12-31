"""The video editor's engine (VID1-01): streaming import of one or two
recordings, the ``video_ingest`` job with its phases and progress, a cancel
that really stops, recovery after a restart, and delete.

Where things live (spec section 2):

* source recordings — the person's material, in the vault:
  ``projects/<slug>/downloads/video/<project_id>/<role>-<safe name>``,
  never modified, trashed (never deleted) on replace or delete (Rule 30);
* proxy, audio, waveform, frames — large and rebuildable:
  ``app_home()/cache/video/<vault_id>/<project_id>/``, under a YAML cap.

Every phase is idempotent: it writes to a temporary name and renames on
success, keyed by the source's sha256 and the settings it used, so a retry
after a crash or a cancel resumes where it stopped and a cancel leaves no
partial output. Every threshold is from ``_meta/video-ingest`` (Rule 12).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
import shutil
import subprocess
import threading
import time
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from agntspace.infra.config import app_home
from agntspace.infra.path_security import confine, safe_filename
from agntspace.infra.process_tree import kill_tree
from agntspace.video import analysis
from agntspace.video.edit_config import load_ingest_config
from agntspace.video.edit_store import ROLES_BY_LAYOUT, VideoEditStore
from agntspace.video.process import run_ffmpeg

log = logging.getLogger(__name__)

__all__ = ["IngestFailure", "UploadRefused", "VideoEditService", "PHASES"]

# arch:deterministic — the phase ORDER is the engine's structure; weights are YAML.
PHASES = ("probe", "audio", "proxy", "silences", "waveform", "sync", "transcribe")


class IngestFailure(Exception):
    """A deterministic failure with a catalog reason (section 8)."""

    def __init__(self, reason: str, detail: str = "") -> None:
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail


class UploadRefused(Exception):
    """An upload the route answers with a status and a reason code."""

    def __init__(self, status: int, reason: str, detail: str, extra: dict[str, Any] | None = None) -> None:
        super().__init__(detail)
        self.status = status
        self.reason = reason
        self.detail = detail
        self.extra = extra or {}


class _Cancelled(Exception):
    pass


_TIMED_OUT = "Preparing took longer than the ceiling for a recording of this length."


def _iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class VideoEditService:
    def __init__(self, *, db: Any, paths: Any, workspace: Any, activity: Any = None, work_queue: Any = None,
                 skills: Any = None, cache_root: Path | None = None, vault_id: str = "", writer: Any = None) -> None:
        self.store = VideoEditStore(db)
        self._writer = writer
        self._paths = paths
        self._workspace = workspace
        self._activity = activity
        self._work_queue = work_queue
        self._skills = skills
        if not vault_id and paths is not None:
            from agntspace.vault.identity import vault_id as _vault_id

            vault_id = _vault_id(paths.root_dir)
        self._cache_root = Path(cache_root) if cache_root else app_home() / "cache" / "video" / (vault_id or "default")
        self._running: set[str] = set()
        self._active_processes: dict[str, Any] = {}
        self._active_processes_lock = threading.Lock()
        self._frame_slots: asyncio.Semaphore | None = None

    # ── configuration and places ──────────────────────────────────────

    def config(self) -> dict[str, Any]:
        return load_ingest_config(self._skills)

    @property
    def edit_list(self) -> Any:
        """The cut's edit list (VID1-02) over the same store."""
        cached = getattr(self, "_edit_list", None)
        if cached is None:
            from agntspace.video.edit_list import EditListService

            root = getattr(self._paths, "root_dir", None) if self._paths is not None else None
            cached = self._edit_list = EditListService(self.store, skills=self._skills, vault_root=root)
        return cached

    def cache_dir(self, pid: str, *, create: bool = True) -> Path:
        d = confine(self._cache_root / pid, self._cache_root)
        if create:
            d.mkdir(parents=True, exist_ok=True)
        return d

    def source_dir_logical(self, project_slug: str, pid: str) -> str:
        return f"projects/{project_slug}/downloads/video/{pid}"

    def source_path(self, source: dict[str, Any]) -> Path:
        from agntspace.projects.workspace import resolve_logical

        return resolve_logical(self._paths, source["logical_path"])

    def _emit(self, category: str, action: str, summary: str, details: dict[str, Any], importance: str = "medium") -> None:
        if self._activity is None:
            return
        try:
            self._activity.log(category, action, summary, details, importance=importance)
        except Exception:  # noqa: BLE001
            log.debug("activity log failed for %s", action, exc_info=True)

    # ── upload ────────────────────────────────────────────────────────

    async def receive_upload(self, project: dict[str, Any], role: str, filename: str, chunks: AsyncIterator[bytes], *,
                             declared_size: int | None, replace: bool = False,
                             trust_reason: str | None = None, recording_ms: int | None = None) -> dict[str, Any]:
        """Stream ``chunks`` to a temporary file inside the destination folder,
        hashing as it writes, then rename it into place. Refusals carry a
        catalog reason. A failed upload leaves no partial file."""
        cfg = self.config().get("upload") or {}
        allowed = ROLES_BY_LAYOUT.get(project["layout"], ())
        if role not in allowed:
            raise UploadRefused(400, "role_invalid", f"A {project['layout']} project takes {', '.join(allowed)}; got {role!r}.")
        try:
            name = safe_filename(filename)
        except Exception as exc:  # noqa: BLE001
            raise UploadRefused(400, "filename_invalid", f"{filename!r} is not a plain file name.") from exc
        existing = await self.store.get_source(project["id"], role)
        if existing is not None and not replace:
            raise UploadRefused(409, "source_exists", f"This project already has a {role} recording ({existing['original_name']}). "
                                "Send it again with replace to swap it; the old file goes to the trash.", {"existing": existing})
        max_bytes = int(cfg.get("max_bytes") or 0)
        if declared_size is not None and max_bytes and declared_size > max_bytes:
            raise UploadRefused(413, "video_too_large", f"{declared_size} bytes is above the {max_bytes}-byte maximum.")
        dest_dir = self._workspace.area_root(project["project"], "downloads") / "video" / project["id"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_dir = confine(dest_dir, Path(self._paths.root_dir))
        if declared_size:
            headroom = float(cfg.get("free_space_headroom") or 0)
            need = int(declared_size * headroom)
            free = shutil.disk_usage(dest_dir).free
            if headroom and free < need:
                raise UploadRefused(507, "video_disk_full", f"{need} bytes are needed for the recording and its working files; {free} are free.")
        if recording_ms is not None:
            name = Path(name).with_suffix(".mp4").name
        stored_name = f"{role}-{name}"
        logical = f"{self.source_dir_logical(project['project'], project['id'])}/{stored_name}"
        if self._writer is not None:
            # The same runtime contract guard + confinement as every vault write.
            # A background job that makes the recording itself (VID1-13
            # narration) passes its trust reason, like the render does.
            auth = {"trust_reason": trust_reason} if trust_reason else {"contract_action": "edit_video"}
            final = confine(self._writer.authorize_stream(logical, **auth), dest_dir)
        else:
            final = confine(dest_dir / stored_name, dest_dir)
        tmp = confine(dest_dir / f".{uuid.uuid4().hex}.part", dest_dir)
        digest = hashlib.sha256()
        size = 0
        try:
            with open(tmp, "wb") as fh:
                async for chunk in chunks:
                    if not chunk:
                        continue
                    size += len(chunk)
                    if max_bytes and size > max_bytes:
                        raise UploadRefused(413, "video_too_large", f"The upload passed the {max_bytes}-byte maximum.")
                    digest.update(chunk)
                    await asyncio.to_thread(fh.write, chunk)
            if size == 0:
                raise UploadRefused(400, "empty_upload", "The upload was empty.")
            probe = await self._ffprobe_json(tmp)
            containers = [str(c) for c in (cfg.get("containers") or [])]
            fmt = str((probe or {}).get("format", {}).get("format_name") or "")
            if not probe or (containers and not any(c in fmt.split(",") or c in fmt for c in containers)):
                raise UploadRefused(415, "video_unreadable", f"{name} could not be read as a video ({fmt or 'no container found'}).")
            if not any(s.get("codec_type") == "video" for s in probe.get("streams") or []):
                raise UploadRefused(415, "video_unreadable", f"{name} has no video stream.")
            if recording_ms is not None:
                if not any(s.get("codec_type") == "audio" for s in probe.get("streams") or []):
                    raise UploadRefused(415, "video_no_audio", "The recorder did not receive microphone audio.")
                await self._finish_recording(tmp, recording_ms, max_bytes)
                size = tmp.stat().st_size
                digest = await asyncio.to_thread(_file_digest, tmp)
            if existing is not None:
                await self._trash_source(project, existing)
            os.replace(tmp, final)
            if self._writer is not None:
                self._writer.note_stream_written(logical, size)
        except BaseException:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass
            raise
        source = await self.store.add_source(pid=project["id"], role=role, logical_path=logical, original_name=name,
                                             size_bytes=size, sha256=digest.hexdigest())
        return source

    async def _finish_recording(self, path: Path, duration_ms: int, max_bytes: int) -> None:
        """Only for the recorder. Ordinary imported files must stay byte-for-byte intact.

        Browser blobs can lack a duration and start the mic late. Use the same
        active clock for both sources. Bound padding so a truncated upload is
        refused rather than extended into an apparently successful recording.
        """
        from agntspace.infra.ffmpeg import ffmpeg_bin

        ff = ffmpeg_bin()
        if not ff:
            raise UploadRefused(503, "ffmpeg_missing", "Install FFmpeg to prepare a browser recording.")
        config = self.config()
        cfg = config.get("recording") or {}
        ing = config.get("ingest") or {}
        if duration_ms <= 0 or duration_ms > int(cfg.get("max_duration_ms") or 43_200_000):
            raise UploadRefused(400, "video_unreadable", "The recording length is outside the supported range.")
        seconds = duration_ms / 1000
        fps = int((config.get("proxy") or {}).get("fps") or 30)
        rate = int((config.get("audio") or {}).get("master_rate") or 48000)
        pad = float(cfg.get("end_padding_seconds") or 1)
        timeout = min(float(ing.get("wall_clock_cap_seconds") or 43200),
                      seconds * float(ing.get("wall_clock_factor") or 3) + float(ing.get("wall_clock_floor_seconds") or 1800))
        out = path.with_suffix(".mp4")
        try:
            result = await run_ffmpeg([
                ff, "-nostdin", "-v", "error", "-protocol_whitelist", "file", "-i", str(path),
                "-map", "0:v:0", "-map", "0:a:0", "-map_metadata", "-1",
                "-vf", f"fps={fps}:start_time=0,scale=trunc(iw/2)*2:trunc(ih/2)*2,tpad=stop_mode=clone:stop_duration={pad}",
                "-af", f"aresample={rate}:async=1:first_pts=0,apad=pad_dur={pad}",
                "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-t", str(seconds), *(["-fs", str(max_bytes)] if max_bytes else []), str(out),
            ], timeout_s=timeout)
            if out.exists() and max_bytes and out.stat().st_size >= max_bytes:
                raise UploadRefused(413, "video_too_large", "The prepared recording exceeds the upload limit.")
            probe = await self._ffprobe_json(out) if result.ok else None
            streams = {s["codec_type"]: float(s.get("duration") or 0) for s in (probe or {}).get("streams", [])}
            if any(abs(streams.get(kind, 0) - seconds) > 1 / fps for kind in ("audio", "video")):
                raise UploadRefused(415, "video_unreadable", "The recording ended early or could not be prepared. Keep the originals and retry.")
            os.replace(out, path)
        finally:
            out.unlink(missing_ok=True)

    async def _trash_source(self, project: dict[str, Any], source: dict[str, Any]) -> None:
        from agntspace.vault.file_ops import FileOpError, trash_managed_path

        root = Path(self._paths.root_dir)
        physical = self.source_path(source)
        if not physical.exists():
            return
        rel = physical.relative_to(root).as_posix()
        within = self._workspace.area_root(project["project"], "downloads").relative_to(root).as_posix()
        try:
            await asyncio.to_thread(trash_managed_path, root, rel, within=within)
        except FileOpError as exc:
            log.warning("could not trash %s: %s", rel, exc)

    # ── ingest: start, cancel, recover ────────────────────────────────

    def missing_roles(self, project: dict[str, Any], sources: list[dict[str, Any]]) -> list[str]:
        have = {s["role"] for s in sources}
        return [r for r in ROLES_BY_LAYOUT.get(project["layout"], ()) if r not in have]

    async def start_ingest(self, pid: str) -> dict[str, Any]:
        """Create the job row and enqueue it. Raises ``UploadRefused(409)``
        when one is already queued or running."""
        active = await self.store.active_job(pid)
        if active is not None:
            raise UploadRefused(409, "ingest_running", "Preparing is already running for this recording.", {"job": active})
        job = await self.store.create_job(pid)
        await self.store.set_status(pid, "ingesting")
        if self._work_queue is not None:
            max_attempts = int((self.config().get("ingest") or {}).get("max_attempts") or 5)
            wq_id = await self._work_queue.enqueue("video_ingest", {"job_id": job["id"]}, max_attempts=max_attempts, deduplicate=False)
            await self.store.update_job(job["id"], work_queue_id=wq_id)
        return await self.store.get_job(job["id"])  # type: ignore[return-value]

    async def cancel(self, job_id: str) -> dict[str, Any] | None:
        """Section 7: flag the row; a queued job is removed from the queue and
        cancelled at once, a running one is stopped by its own poll."""
        job = await self.store.get_job(job_id)
        if job is None or job["status"] in ("completed", "failed", "cancelled"):
            return job
        await self.store.request_cancel(job_id)
        await self._stop_active_process(job_id)
        if job["status"] == "queued":
            removed = True
            if self._work_queue is not None and job.get("work_queue_id"):
                removed = await self._work_queue.cancel_job(int(job["work_queue_id"]))
            if removed:
                await self._finish_cancelled(job)
        return await self.store.get_job(job_id)

    def _observe_active_process(self, job_id: str, proc: Any | None) -> None:
        with self._active_processes_lock:
            if proc is None:
                self._active_processes.pop(job_id, None)
            else:
                self._active_processes[job_id] = proc

    async def _stop_active_process(self, job_id: str) -> None:
        """Do not acknowledge Cancel while the owned media child still lives."""
        with self._active_processes_lock:
            proc = self._active_processes.get(job_id)
        if proc is None or proc.poll() is not None:
            return

        def _kill_and_reap() -> None:
            kill_tree(proc, tree=True, group=True)
            try:
                proc.wait(timeout=1.5)
            except subprocess.TimeoutExpired:
                kill_tree(proc, tree=True, group=True)
                try:
                    proc.wait(timeout=0.25)
                except subprocess.TimeoutExpired:
                    pass

        await asyncio.to_thread(_kill_and_reap)

    async def _finish_cancelled(self, job: dict[str, Any]) -> None:
        # The spec has four project statuses; a stopped project with every file
        # present is ``awaiting_sources`` with no missing roles, which the list
        # shows as "Not prepared" and the Sources tab offers Start for.
        await self.store.update_job(job["id"], status="cancelled", finished_at=_iso())
        kind = job.get("kind") or "ingest"
        if kind == "ingest":
            await self.store.set_status(job["video_project_id"], "awaiting_sources")
        elif kind == "render":
            row = await self.store.render_for_job(job["id"])
            if row is not None:
                await self.store.update_render(row["id"], status="cancelled")

    async def recover_interrupted(self) -> int:
        """After a restart: a job whose row says ``running`` while its queue
        row is pending again goes back to ``queued`` (its phases resume); one
        whose queue row is gone is marked interrupted."""
        n = 0
        for job in await self.store.jobs_with_status("running"):
            row = None
            if self._work_queue is not None and job.get("work_queue_id"):
                try:
                    row = await self._work_queue.get_job(int(job["work_queue_id"]))
                except Exception:  # noqa: BLE001
                    row = None
            if row and str(row.get("status")) in ("pending", "failed"):
                await self.store.update_job(job["id"], status="queued")
            elif row and str(row.get("status")) == "running":
                continue
            else:
                kind = job.get("kind") or "ingest"
                # arch:deterministic — each job kind's catalog reason for "stopped by a restart"
                reason = {"render": "render_failed", "cut_draft": "video_cut_draft_failed"}.get(kind, "video_ingest_interrupted")
                await self.store.update_job(job["id"], status="failed", error_reason=reason,
                                            error_detail="AgntSpace stopped while this was running.", finished_at=_iso())
                if kind == "ingest":
                    await self.store.set_status(job["video_project_id"], "failed")
                elif kind == "render":
                    row = await self.store.render_for_job(job["id"])
                    if row is not None:
                        await self.store.update_render(row["id"], status="failed")
            n += 1
        return n

    # ── ingest: the handler ───────────────────────────────────────────

    async def run_ingest(self, job_id: str) -> dict[str, Any]:
        """The ``video_ingest`` work-queue handler body. Deterministic
        failures and cancels return normally (no retry); the job row carries
        the outcome."""
        job = await self.store.get_job(job_id)
        if job is None:
            return {"ok": False, "reason": "job_missing"}
        if job["status"] in ("completed", "failed", "cancelled"):
            return {"ok": True, "status": job["status"], "skipped": True}
        pid = job["video_project_id"]
        project = await self.store.get_project(pid)
        if project is None:
            await self.store.update_job(job_id, status="failed", error_reason="video_unreadable", error_detail="The project no longer exists.")
            return {"ok": False, "reason": "project_missing"}
        if job["cancel_requested"]:
            await self._finish_cancelled(job)
            return {"ok": True, "status": "cancelled"}
        sources = await self.store.sources(pid)
        missing = self.missing_roles(project, sources)
        if missing:
            await self.store.update_job(job_id, status="failed", error_reason="video_unreadable",
                                        error_detail=f"Missing recording: {', '.join(missing)}.", finished_at=_iso())
            await self.store.set_status(pid, "awaiting_sources")
            return {"ok": False, "reason": "missing_sources"}

        cfg = self.config()
        run = _Run(self, job_id, project, sources, cfg)
        self._running.add(pid)
        await self.store.update_job(job_id, status="running", started_at=job.get("started_at") or _iso(), error_reason=None, error_detail=None)
        await self.store.set_status(pid, "ingesting")
        try:
            timings = await run.execute()
        except _Cancelled:
            run.cleanup_partial()
            await self._finish_cancelled(job)
            self._emit("system", "video_ingest_cancelled", f"Preparing {project['title']} was stopped", {"project": pid, "phase": run.phase})
            return {"ok": True, "status": "cancelled", "phase": run.phase}
        except IngestFailure as exc:
            run.cleanup_partial()
            await self.store.update_job(job_id, status="failed", error_reason=exc.reason, error_detail=exc.detail[:2000], finished_at=_iso())
            await self.store.set_status(pid, "failed")
            self._emit("system", "video_ingest_failed", f"Preparing {project['title']} failed in {run.phase}: {exc.reason}",
                       {"project": pid, "phase": run.phase, "reason": exc.reason, "detail": exc.detail[:500]})
            return {"ok": False, "status": "failed", "reason": exc.reason}
        except Exception as exc:  # noqa: BLE001 — anything else is an interruption the person can continue
            log.exception("video ingest %s interrupted in %s", job_id, run.phase)
            run.cleanup_partial()
            await self.store.update_job(job_id, status="failed", error_reason="video_ingest_interrupted",
                                        error_detail=f"{type(exc).__name__}: {exc}"[:2000], finished_at=_iso())
            await self.store.set_status(pid, "failed")
            self._emit("system", "video_ingest_failed", f"Preparing {project['title']} stopped in {run.phase}",
                       {"project": pid, "phase": run.phase, "reason": "video_ingest_interrupted", "detail": str(exc)[:500]})
            return {"ok": False, "status": "failed", "reason": "video_ingest_interrupted"}
        finally:
            self._running.discard(pid)
        await self.store.update_job(job_id, status="completed", phase=None, progress=1.0, finished_at=_iso())
        await self.store.set_status(pid, "ready")
        self._emit("system", "video_ingest_completed", f"{project['title']} is prepared and its transcript is ready",
                   {"project": pid, "phase_seconds": timings})
        # VID1-02: the first cut is drafted by itself, without being asked.
        from agntspace.video.cut_draft import request_draft_after_ingest

        await request_draft_after_ingest(self, pid)
        await asyncio.to_thread(self.enforce_cache_cap)
        return {"ok": True, "status": "completed", "phase_seconds": timings}

    def wall_clock_seconds(self) -> int:
        ing = self.config().get("ingest") or {}
        return int(ing.get("wall_clock_cap_seconds") or 43200)

    # ── media for the page ────────────────────────────────────────────

    def proxy_path(self, pid: str, source: dict[str, Any]) -> Path:
        return self.cache_dir(pid, create=False) / _proxy_name(source, self.config())

    def waveform_path(self, pid: str, source: dict[str, Any]) -> Path:
        return self.cache_dir(pid, create=False) / _waveform_name(source, self.config())

    async def frame(self, pid: str, source: dict[str, Any], t_ms: int) -> Path:
        """One JPEG still at ``t_ms`` from the proxy (or the source before the
        proxy exists), cached by time.

        Any reader can call this, so it is bounded by the ``frames`` YAML: the
        time is clamped to the recording and rounded to ``step_ms`` (a finite
        set of stills per recording), at most ``max_concurrent`` are made at
        once, and at most ``max_cached`` are kept per project, oldest removed
        first."""
        from agntspace.infra.ffmpeg import ffmpeg_bin

        cfg = self.config().get("frames") or {}
        step = max(1, int(cfg.get("step_ms") or 40))
        keep = max(1, int(cfg.get("max_cached") or 200))
        if self._frame_slots is None:
            self._frame_slots = asyncio.Semaphore(max(1, int(cfg.get("max_concurrent") or 2)))

        duration_ms = int(float((source.get("probe") or {}).get("duration") or 0.0) * 1000)
        t = max(0, int(t_ms))
        if duration_ms > 0:
            t = min(t, max(0, duration_ms - 1))
        t = (t // step) * step

        ff = ffmpeg_bin()
        if not ff:
            raise IngestFailure("ffmpeg_missing")
        proxy = self.proxy_path(pid, source)
        src = proxy if proxy.is_file() else self.source_path(source)
        cache = self.cache_dir(pid)
        out = cache / f"frame-{source['role']}-{t}.jpg"
        if out.is_file():
            return out
        async with self._frame_slots:
            if not out.is_file():
                tmp = cache / f"frame-{source['role']}-{t}.part.jpg"
                res = await run_ffmpeg([ff, "-hide_banner", "-y", "-ss", f"{t / 1000:.3f}", "-i", str(src),
                                        "-frames:v", "1", "-q:v", "3", str(tmp)])
                if not res.ok or not tmp.is_file():
                    tmp.unlink(missing_ok=True)
                    raise IngestFailure("video_unreadable", res.stderr_tail[-500:])
                os.replace(tmp, out)
                self._evict_frames(cache, keep, protect=out)
        return out

    @staticmethod
    def _evict_frames(cache: Path, keep: int, *, protect: Path) -> None:
        stills = [p for p in cache.glob("frame-*.jpg") if not p.name.endswith(".part.jpg")]
        if len(stills) <= keep:
            return
        stills.sort(key=lambda p: p.stat().st_mtime)
        for old in stills[: len(stills) - keep]:
            if old != protect:
                old.unlink(missing_ok=True)

    # ── delete ────────────────────────────────────────────────────────

    async def delete_project(self, project: dict[str, Any]) -> dict[str, Any]:
        """Sources to the trash (restorable, Rule 30), the cache removed (it is
        rebuildable, not the person's material), rows deleted."""
        active = await self.store.active_job(project["id"])
        if active is not None:
            await self.cancel(active["id"])
        trashed = 0
        for source in await self.store.sources(project["id"]):
            if self.source_path(source).exists():
                await self._trash_source(project, source)
                trashed += 1
        cache = self.cache_dir(project["id"], create=False)
        if cache.exists():
            await asyncio.to_thread(shutil.rmtree, cache, True)
        await self.store.delete_project_rows(project["id"])
        return {"trashed": trashed}

    # ── cache cap ─────────────────────────────────────────────────────

    def enforce_cache_cap(self) -> int:
        """Remove the oldest project caches until under the YAML cap — never a
        running job's. Returns how many were removed."""
        cap = int((self.config().get("cache") or {}).get("max_bytes") or 0)
        if not cap or not self._cache_root.is_dir():
            return 0
        dirs = []
        total = 0
        for d in self._cache_root.iterdir():
            if not d.is_dir():
                continue
            size = sum(f.stat().st_size for f in d.rglob("*") if f.is_file())
            dirs.append((d.stat().st_mtime, d, size))
            total += size
        removed = 0
        for _mtime, d, size in sorted(dirs):
            if total <= cap:
                break
            if d.name in self._running:
                continue
            shutil.rmtree(d, ignore_errors=True)
            total -= size
            removed += 1
        return removed

    # ── helpers ───────────────────────────────────────────────────────

    async def _ffprobe_json(self, path: Path) -> dict[str, Any] | None:
        from agntspace.infra.ffmpeg import ffprobe_bin

        fp = ffprobe_bin()
        if not fp:
            raise UploadRefused(503, "ffmpeg_missing", "FFmpeg (ffprobe) is not installed; recordings cannot be read.")
        res = await run_ffmpeg([fp, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                               capture_stdout=True, timeout_s=60)
        if res.returncode != 0:
            return None
        try:
            return json.loads(res.stdout or "{}")
        except ValueError:
            return None


def _file_digest(path: Path) -> Any:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256")


def _short(source: dict[str, Any]) -> str:
    return str(source.get("sha256") or "nohash")[:12]


def _settings_tag(*parts: Any) -> str:
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()[:8]  # noqa: S324 — a cache key


def _proxy_name(source: dict[str, Any], cfg: dict[str, Any]) -> str:
    px = cfg.get("proxy") or {}
    size = px.get(source["role"]) or px.get("screen") or {}
    return f"proxy-{source['role']}-{_short(source)}-{_settings_tag(size, px.get('fps'), px.get('audio_bitrate'))}.mp4"


def _waveform_name(source: dict[str, Any], cfg: dict[str, Any]) -> str:
    rate = (cfg.get("waveform") or {}).get("peaks_per_second")
    return f"waveform-{_short(source)}-{rate}.json"


class _Run:
    """One execution of the ingest phases for one job."""

    def __init__(self, svc: VideoEditService, job_id: str, project: dict[str, Any], sources: list[dict[str, Any]], cfg: dict[str, Any]) -> None:
        self.svc = svc
        self.store = svc.store
        self.job_id = job_id
        self.project = project
        self.pid = project["id"]
        self.sources = {s["role"]: s for s in sources}
        self.cfg = cfg
        ing = cfg.get("ingest") or {}
        self.weights = {k: float(v) for k, v in (ing.get("phase_weights") or {}).items()}
        self.poll = float(ing.get("cancel_poll_seconds") or 0.5)
        self.write_interval = float(ing.get("progress_write_interval_seconds") or 1.0)
        self.phase = "probe"
        self.done_weight = 0.0
        self._last_write = 0.0
        self._partials: list[Path] = []
        self.cache = svc.cache_dir(self.pid)
        self.duration = 0.0
        # Set once the probe knows the length (section 6.6); until then no limit.
        self.deadline = float("inf")
        self.timed_out = False

    # progress / cancel ------------------------------------------------

    def _phase_weight(self, phase: str) -> float:
        if phase == "sync" and self.project["layout"] != "two_files":
            return 0.0
        return self.weights.get(phase, 0.0)

    def _total_weight(self) -> float:
        return sum(self._phase_weight(p) for p in PHASES) or 1.0

    async def progress(self, fraction: float, *, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self._last_write < self.write_interval:
            return
        self._last_write = now
        value = (self.done_weight + self._phase_weight(self.phase) * max(0.0, min(1.0, fraction))) / self._total_weight()
        await self.store.update_job(self.job_id, phase=self.phase, progress=round(min(value, 0.999), 4))

    async def cancelled(self) -> bool:
        """True when the person cancelled OR the per-recording time limit has
        passed. Both stop a running phase through the same poll; ``execute``
        tells them apart through ``self.timed_out``."""
        if time.monotonic() > self.deadline:
            self.timed_out = True
            return True
        return await self.store.cancel_requested(self.job_id)

    async def check_cancel(self) -> None:
        if await self.cancelled():
            raise _Cancelled()

    def tmp(self, final: Path) -> Path:
        p = final.with_name(f".{final.name}.part{final.suffix}")
        self._partials.append(p)
        return p

    def cleanup_partial(self) -> None:
        for p in self._partials:
            try:
                p.unlink(missing_ok=True)
            except OSError:
                pass

    async def ffmpeg(self, argv: list[str], *, duration_s: float | None = None, stderr_lines: int | None = 60) -> Any:
        res = await run_ffmpeg(argv, duration_s=duration_s, on_progress=self.progress if duration_s else None,
                               cancelled=self.cancelled, poll_seconds=self.poll, stderr_lines=stderr_lines,
                               process_observer=self.observe_process)
        if res.cancelled:
            raise _Cancelled()
        return res

    def observe_process(self, proc: Any | None) -> None:
        self.svc._observe_active_process(self.job_id, proc)

    # phases -------------------------------------------------------------

    async def execute(self) -> dict[str, float]:
        from agntspace.infra.ffmpeg import resolve

        status = await asyncio.to_thread(resolve)
        if not status.get("ok"):
            raise IngestFailure(str(status.get("reason") or "ffmpeg_missing"), str(status.get("detail") or ""))
        self.ff = str(status["ffmpeg"])
        self.fp = str(status["ffprobe"])
        self.encoders = dict(status.get("encoders") or {})
        timings: dict[str, float] = {}
        for phase in PHASES:
            if self._phase_weight(phase) == 0.0 and phase == "sync":
                continue
            self.phase = phase
            started = time.monotonic()
            try:
                await self.check_cancel()
                await self.progress(0.0, force=True)
                await getattr(self, f"_phase_{phase}")()
            except _Cancelled:
                if self.timed_out:
                    raise IngestFailure("video_ingest_interrupted", _TIMED_OUT) from None
                raise
            timings[phase] = round(time.monotonic() - started, 2)
            self.done_weight += self._phase_weight(phase)
            if phase == "probe":
                ing = self.cfg.get("ingest") or {}
                ceiling = float(ing.get("wall_clock_factor") or 3.0) * self.duration + float(ing.get("wall_clock_floor_seconds") or 1800)
                self.deadline = time.monotonic() + ceiling
            elif time.monotonic() > self.deadline:
                raise IngestFailure("video_ingest_interrupted", _TIMED_OUT)
        return timings

    def speech_role(self) -> str:
        return "camera" if self.project["layout"] == "two_files" else "combined"

    async def _phase_probe(self) -> None:
        pcfg = self.cfg.get("probe") or {}
        for role, source in self.sources.items():
            probe = source.get("probe") or {}
            if probe.get("sha256") != source["sha256"]:
                path = self.svc.source_path(source)
                res = await run_ffmpeg([self.fp, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                                       capture_stdout=True, cancelled=self.cancelled, poll_seconds=self.poll,
                                       process_observer=self.observe_process)
                if res.cancelled:
                    raise _Cancelled()
                try:
                    data = json.loads(res.stdout or "{}")
                except ValueError:
                    data = {}
                if res.returncode != 0 or not data.get("streams"):
                    raise IngestFailure("video_unreadable", f"{source['original_name']}: {res.stderr_tail[-400:]}")
                n = int(pcfg.get("vfr_sample_packets") or 300)
                pts_res = await run_ffmpeg([self.fp, "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time",
                                            "-read_intervals", f"%+#{n}", "-of", "csv=p=0", str(path)],
                                           capture_stdout=True, cancelled=self.cancelled, poll_seconds=self.poll,
                                           process_observer=self.observe_process)
                pts = []
                for line in (pts_res.stdout or "").splitlines():
                    try:
                        pts.append(float(line.strip().split(",")[0]))
                    except ValueError:
                        continue
                probe = analysis.parse_probe(data, vfr_tolerance=float(pcfg.get("vfr_tolerance") or 0.01), frame_pts=pts,
                                             interval_spread=float(pcfg.get("vfr_interval_spread") or 0.25))
                probe["sha256"] = source["sha256"]
                await self.store.set_probe(source["id"], probe)
                source["probe"] = probe
            if not probe.get("has_video"):
                raise IngestFailure("video_unreadable", f"{source['original_name']} has no video stream.")
            if role in ("camera", "combined") and not probe.get("has_audio"):
                raise IngestFailure("video_no_audio", f"{source['original_name']} has no audio stream.")
        self.duration = max(float((s.get("probe") or {}).get("duration") or 0.0) for s in self.sources.values())

    def _speech_wav(self, role: str) -> Path:
        rate = int((self.cfg.get("audio") or {}).get("speech_rate") or 16000)
        return self.cache / f"speech-{role}-{_short(self.sources[role])}-{rate}.wav"

    async def _extract_wav(self, role: str, out: Path, rate: int, channels: int, share: float, base: float) -> None:
        if out.is_file():
            return
        src = self.svc.source_path(self.sources[role])
        tmp = self.tmp(out)
        dur = float((self.sources[role].get("probe") or {}).get("duration") or 0.0)

        async def prog(f: float) -> None:
            await self.progress(base + share * f)

        res = await run_ffmpeg([self.ff, "-hide_banner", "-y", "-i", str(src), "-vn", "-ac", str(channels), "-ar", str(rate),
                                "-c:a", "pcm_s16le", "-f", "wav", str(tmp)],
                               duration_s=dur or None, on_progress=prog, cancelled=self.cancelled, poll_seconds=self.poll,
                               process_observer=self.observe_process)
        if res.cancelled:
            raise _Cancelled()
        if res.returncode != 0 or not tmp.is_file():
            raise IngestFailure("video_unreadable", res.stderr_tail[-500:])
        os.replace(tmp, out)

    async def _phase_audio(self) -> None:
        a = self.cfg.get("audio") or {}
        role = self.speech_role()
        await self._extract_wav(role, self._speech_wav(role), int(a.get("speech_rate") or 16000), 1, 0.5, 0.0)
        master = self.cache / f"master-{role}-{_short(self.sources[role])}-{int(a.get('master_rate') or 48000)}.wav"
        await self._extract_wav(role, master, int(a.get("master_rate") or 48000), 2, 0.5, 0.5)

    def _encoder_order(self) -> list[dict[str, Any]]:
        out = []
        for enc in (self.cfg.get("proxy") or {}).get("encoders") or []:
            name = str(enc.get("name") or "")
            if name and self.encoders.get(name, name == "libx264"):
                out.append(enc)
        return out or [{"name": "libx264", "args": ["-preset", "veryfast", "-crf", "26"]}]

    async def _phase_proxy(self) -> None:
        px = self.cfg.get("proxy") or {}
        fps = int(px.get("fps") or 30)
        durations = {r: float((s.get("probe") or {}).get("duration") or 0.0) for r, s in self.sources.items()}
        total = sum(durations.values()) or 1.0
        base = 0.0
        for role, source in sorted(self.sources.items()):
            share = durations[role] / total
            final = self.cache / _proxy_name(source, self.cfg)
            if not final.is_file():
                size = px.get(role) or px.get("screen") or {"width": 1280, "height": 720}
                w, h = int(size.get("width") or 1280), int(size.get("height") or 720)
                vf = f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,fps={fps}"
                src = self.svc.source_path(source)
                has_audio = bool((source.get("probe") or {}).get("has_audio"))
                last_err = ""
                for enc in self._encoder_order():
                    tmp = self.tmp(final)

                    async def prog(f: float, _b: float = base, _s: float = share) -> None:
                        await self.progress(_b + _s * f)

                    argv = [self.ff, "-hide_banner", "-y", "-i", str(src), "-map", "0:v:0", "-vf", vf, "-fps_mode", "cfr",
                            "-c:v", str(enc["name"]), *[str(x) for x in enc.get("args") or []], "-pix_fmt", "yuv420p"]
                    if has_audio:
                        argv += ["-map", "0:a:0?", "-c:a", "aac", "-b:a", str(px.get("audio_bitrate") or "128k"), "-ar", "48000"]
                    argv += ["-movflags", "+faststart", str(tmp)]
                    res = await run_ffmpeg(argv, duration_s=durations[role] or None, on_progress=prog,
                                           cancelled=self.cancelled, poll_seconds=self.poll,
                                           process_observer=self.observe_process)
                    if res.cancelled:
                        raise _Cancelled()
                    if res.returncode == 0 and tmp.is_file():
                        os.replace(tmp, final)
                        break
                    tmp.unlink(missing_ok=True)
                    last_err = res.stderr_tail[-500:]
                    log.info("proxy encoder %s failed for %s; trying the next one", enc["name"], role)
                else:
                    raise IngestFailure("video_unreadable", last_err or "No encoder could make the preview copy.")
            base += share
            await self.progress(base, force=True)

    async def _phase_silences(self) -> None:
        marker = self.cache / f"silences-{_short(self.sources[self.speech_role()])}-{_settings_tag(self.cfg.get('silences'))}.done"
        if marker.is_file():
            return
        s = self.cfg.get("silences") or {}
        wav = self._speech_wav(self.speech_role())
        res = await self.ffmpeg([self.ff, "-hide_banner", "-nostats", "-i", str(wav), "-af",
                                 f"silencedetect=noise={float(s.get('noise_floor_db') or -35)}dB:d={float(s.get('min_seconds') or 0.5)}",
                                 "-f", "null", "-"], stderr_lines=None)
        if res.returncode != 0:
            raise IngestFailure("video_unreadable", res.stderr_tail[-500:])
        spans = analysis.parse_silences(res.stderr_tail, duration_s=self.duration)
        await self.store.save_silences(self.pid, spans)
        marker.write_text(str(len(spans)), encoding="utf-8")

    async def _phase_waveform(self) -> None:
        source = self.sources[self.speech_role()]
        out = self.cache / _waveform_name(source, self.cfg)
        if out.is_file():
            return
        rate = int((self.cfg.get("waveform") or {}).get("peaks_per_second") or 50)
        samples, sr = await asyncio.to_thread(analysis.read_pcm16_mono, self._speech_wav(self.speech_role()))
        data = await asyncio.to_thread(analysis.peaks, samples, sr, rate)
        tmp = self.tmp(out)
        tmp.write_text(json.dumps({"peaks_per_second": rate, "peaks": data}), encoding="utf-8")
        os.replace(tmp, out)

    async def _phase_sync(self) -> None:
        if self.project["layout"] != "two_files":
            return
        project = await self.store.get_project(self.pid) or self.project
        if project.get("sync_source") == "user":
            return  # the person's nudge stands
        sc = self.cfg.get("sync") or {}
        screen = self.sources["screen"]
        if not (screen.get("probe") or {}).get("has_audio"):
            await self.store.set_sync(self.pid, 0, "assumed_zero")
            return
        rate = int((self.cfg.get("audio") or {}).get("speech_rate") or 16000)
        await self._extract_wav("screen", self._speech_wav("screen"), rate, 1, 0.6, 0.0)
        env_rate = int(sc.get("envelope_rate") or 100)
        window = float(sc.get("analysis_seconds") or 180.0)

        def _envs() -> tuple[list[float], list[float]]:
            a, ra = analysis.read_pcm16_mono(self._speech_wav("screen"))
            b, rb = analysis.read_pcm16_mono(self._speech_wav("camera"))
            a = a[: int(window * ra)]
            b = b[: int(window * rb)]
            return analysis.envelope(a, ra, env_rate), analysis.envelope(b, rb, env_rate)

        ea, eb = await asyncio.to_thread(_envs)
        offset, _conf, confident = await asyncio.to_thread(
            analysis.estimate_offset, ea, eb, env_rate,
            search_seconds=float(sc.get("search_seconds") or 10.0), min_confidence=float(sc.get("min_confidence") or 0.35),
        )
        if confident:
            await self.store.set_sync(self.pid, offset, "audio")
        else:
            await self.store.set_sync(self.pid, 0, "assumed_zero")

    async def _detect_language(self, transcribe: Any, models: dict[str, Any], seconds: int) -> str | None:
        """Section 6.4: the language of the first ``seconds`` of speech, so the
        matching model can be loaded. ``None`` (auto-detect inside the full
        run) when detection is off, fails or finds nothing; never a guess."""
        if seconds <= 0:
            return None
        clip = self.cache / f"detect-{_short(self.sources[self.speech_role()])}-{seconds}s.wav"
        if not clip.is_file():
            part = self.tmp(clip)
            await self.ffmpeg([self.ff, "-hide_banner", "-y", "-i", str(self._speech_wav(self.speech_role())),
                               "-t", str(seconds), "-c", "copy", str(part)])
            part.replace(clip)
        try:
            result = await transcribe(clip, word_timestamps=False, language=None,
                                      model=str(models.get("default", "auto") or "auto"))
        except Exception:  # noqa: BLE001 - detection is advisory; the full run still auto-detects
            log.warning("video ingest: language detection failed for %s", self.pid, exc_info=True)
            return None
        lang = str(getattr(result, "language", "") or "").strip().lower()
        return lang or None

    async def _phase_transcribe(self) -> None:
        source = self.sources[self.speech_role()]
        summary = await self.store.transcript_summary(self.pid)
        if summary is not None and summary["source_id"] == source["id"]:
            return
        from agntspace.llm.transcribe import TranscriptionCancelled, transcribe_file_segments

        tc = self.cfg.get("transcribe") or {}
        models = tc.get("models") or {}
        language = str(tc.get("language") or "") or None
        if language is None:
            language = await self._detect_language(transcribe_file_segments, models, int(tc.get("detect_seconds") or 30))
        model = str(models.get(language or "", models.get("default", "auto")) or "auto")
        stop = threading.Event()
        latest = {"end": 0.0}
        duration = self.duration or 1.0

        def on_segment(end_s: float) -> bool:
            latest["end"] = end_s
            return stop.is_set()

        task = asyncio.create_task(transcribe_file_segments(
            self._speech_wav(self.speech_role()), word_timestamps=True, language=language, model=model, on_segment=on_segment,
        ))
        try:
            while not task.done():
                await asyncio.wait({task}, timeout=self.poll)
                if task.done():
                    break
                if await self.cancelled():
                    stop.set()
                await self.progress(latest["end"] / duration)
            result = task.result()
        except TranscriptionCancelled as exc:
            raise _Cancelled() from exc
        if stop.is_set():
            raise _Cancelled()
        if result.backend == "none" or not result.timed and result.segments:
            raise IngestFailure("stt_word_timing_unavailable", "No speech engine with word timing is installed for this request.")
        words: list[dict[str, Any]] = []
        for seg_idx, seg in enumerate(result.segments):
            for w in seg.words:
                words.append({"start_ms": int(round(w.start * 1000)), "end_ms": int(round(w.end * 1000)), "text": w.text,
                              "probability": w.probability, "segment_idx": seg_idx})
        if result.segments and not words:
            raise IngestFailure("stt_word_timing_unavailable", f"{result.backend} returned text without word timing.")
        await self.store.save_transcript(pid=self.pid, source_id=source["id"], backend=result.backend,
                                         model=result.backend_detail or model, language=result.language or (language or ""), words=words)
