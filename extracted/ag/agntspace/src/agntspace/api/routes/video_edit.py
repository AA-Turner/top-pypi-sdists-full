"""Video editor REST API (VID1-01): edit projects, streaming import of one or
two recordings, the ingest job, the word-level transcript, the proxy player
and FFmpeg's status.

Every list returns ``{items, total, has_more}`` (Rule 20). Every mutating
route has a button in ``/videos`` and a ``video-edit`` CLI command (Rules 8,
24), maps to ``edit_video`` in ``ROUTE_CONTRACT_MAP`` and has an activity row
(Rule 13). Failures carry a catalog reason and are annotated with cause and
remedies (Rule 26).
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from agntspace.automation.remediation import annotate_remediation
from agntspace.video.edit_store import LAYOUTS, ROLES_BY_LAYOUT

log = logging.getLogger(__name__)

router = APIRouter(prefix="/video", tags=["video-edit"])


# ── shared helpers (the agent tools read these too — Rule 25) ─────────────

def _svc(request: Request) -> Any:
    svc = getattr(request.app.state, "video_edit", None)
    if svc is None:
        raise HTTPException(status_code=503, detail="The video editor is not available in this process.")
    return svc


def _catalog(request: Request) -> Any:
    return getattr(request.app.state, "remediation_catalog", None)


def annotate_job(job: dict[str, Any] | None, catalog: Any) -> dict[str, Any] | None:
    if job and job.get("status") == "failed" and job.get("error_reason"):
        annotate_remediation([job], catalog, signal_keys=("error_reason",), error_keys=("error_detail",))
    return job


def _probe_summary(probe: dict[str, Any] | None) -> dict[str, Any] | None:
    if not probe:
        return None
    keys = ("duration", "width", "height", "codec", "avg_frame_rate", "vfr", "rotation", "has_audio", "audio_codec", "container")
    return {k: probe.get(k) for k in keys}


async def project_summary(svc: Any, project: dict[str, Any]) -> dict[str, Any]:
    """One row of the project list — the route and ``list_video_projects``
    share it, so the agent and the page cannot disagree."""
    sources = await svc.store.sources(project["id"])
    durations = [float((s.get("probe") or {}).get("duration") or 0.0) for s in sources]
    transcript = await svc.store.transcript_summary(project["id"])
    job = await svc.store.latest_job(project["id"])
    return {
        **project,
        "duration": max(durations) if durations else None,
        "sources": [s["role"] for s in sources],
        "missing_roles": svc.missing_roles(project, sources),
        "language": (transcript or {}).get("language"),
        "word_count": (transcript or {}).get("word_count"),
        "job": {k: job.get(k) for k in ("id", "status", "phase", "progress", "error_reason")} if job else None,
    }


async def list_projects_page(svc: Any, *, limit: int, offset: int) -> dict[str, Any]:
    page = await svc.store.list_projects(limit=limit, offset=offset)
    page["items"] = [await project_summary(svc, p) for p in page["items"]]
    return page


async def transcript_window(svc: Any, pid: str, *, start_ms: int | None, end_ms: int | None,
                            limit: int, offset: int) -> dict[str, Any]:
    """Words (and silences) in a time window — the route and
    ``get_video_transcript`` share it."""
    page = await svc.store.words(pid, start_ms=start_ms, end_ms=end_ms, limit=limit, offset=offset)
    page["silences"] = await svc.store.silences(pid, start_ms=start_ms, end_ms=end_ms)
    gap = float((svc.config().get("silences") or {}).get("show_gap_seconds") or 0.7)
    page["show_gap_ms"] = int(gap * 1000)
    return page


async def _project_or_404(svc: Any, pid: str) -> dict[str, Any]:
    project = await svc.store.get_project(pid)
    if project is None:
        raise HTTPException(status_code=404, detail=f"No video project {pid!r}.")
    return project


def _refusal(request: Request, status: int, reason: str, detail: str, extra: dict[str, Any] | None = None) -> JSONResponse:
    body: dict[str, Any] = {"reason": reason, "detail": detail, **(extra or {})}
    annotate_remediation([body], _catalog(request), signal_keys=("reason",), error_keys=("detail",))
    return JSONResponse(status_code=status, content={"detail": body})


async def _emit(request: Request, category: str, action: str, summary: str, details: dict[str, Any], importance: str = "medium") -> None:
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is not None:
        try:
            activity.log(category, action, summary, details, importance=importance)
        except Exception:  # noqa: BLE001
            log.debug("activity log failed", exc_info=True)
    request.state.activity_recorded = True


# ── FFmpeg ────────────────────────────────────────────────────────────────

@router.get("/ffmpeg")
async def ffmpeg_status(request: Request) -> dict[str, Any]:
    from agntspace.integrations.computer_status import build_ffmpeg_status

    return await asyncio.to_thread(build_ffmpeg_status, request.app.state)


@router.post("/ffmpeg/recheck")
async def ffmpeg_recheck(request: Request) -> dict[str, Any]:
    from agntspace.infra.ffmpeg import invalidate
    from agntspace.integrations.computer_status import build_ffmpeg_status

    invalidate()
    return await asyncio.to_thread(build_ffmpeg_status, request.app.state, fresh=True)


# ── projects ──────────────────────────────────────────────────────────────

class RenameBody(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)


class CameraBoxBody(BaseModel):
    x: float = Field(..., ge=0.0, le=1.0)
    y: float = Field(..., ge=0.0, le=1.0)
    w: float = Field(..., gt=0.0, le=1.0)
    h: float = Field(..., gt=0.0, le=1.0)


class CreateProjectBody(BaseModel):
    title: str = Field("", max_length=200)
    project: str = Field("personal", max_length=120)
    layout: str
    camera_box: CameraBoxBody | None = None


class SyncBody(BaseModel):
    offset_ms: int = Field(..., ge=-600_000, le=600_000)


@router.post("/projects")
async def create_project(request: Request, body: CreateProjectBody) -> dict[str, Any]:
    svc = _svc(request)
    if body.layout not in LAYOUTS:
        raise HTTPException(status_code=400, detail=f"layout must be one of {', '.join(LAYOUTS)}.")
    box = body.camera_box
    if box and (body.layout != "two_files" or box.x + box.w > 1 or box.y + box.h > 1):
        raise HTTPException(status_code=400, detail="Place the camera inside the screen of a two-file recording.")
    workspace = getattr(request.app.state, "workspace", None)
    slug = (body.project or "personal").strip() or "personal"
    if workspace is not None:
        slug = workspace.normalize_slug(slug)
        if not workspace.project_exists(slug):
            raise HTTPException(status_code=400, detail=f"There is no AgntSpace project {slug!r}.")
    # An empty title is filled from the first file's name on upload (spec 1);
    # the page shows a translated placeholder until then.
    title = body.title.strip()
    project = await svc.store.create_project(title=title, project_slug=slug, layout=body.layout)
    if box:
        await svc.store.set_camera_box(project["id"], box.model_dump(), "recorder")
        project = await svc.store.get_project(project["id"])
    elif body.layout == "one_file":
        default_box = (svc.config().get("camera_box") or {}).get("default")
        if not default_box:
            raise HTTPException(status_code=500, detail="camera_box.default is missing from the video-ingest skill YAML.")
        box, source = await svc.store.suggest_camera_box(default_box)
        await svc.store.set_camera_box(project["id"], box, source)
        project = await svc.store.get_project(project["id"])
    return {**project, "roles": list(ROLES_BY_LAYOUT[body.layout])}


@router.get("/projects")
async def list_projects(request: Request, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    svc = _svc(request)
    return await list_projects_page(svc, limit=max(1, min(int(limit), 200)), offset=max(0, int(offset)))


@router.get("/projects/{pid}")
async def get_project(request: Request, pid: str) -> dict[str, Any]:
    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    sources = await svc.store.sources(pid)
    job = annotate_job(await svc.store.latest_job(pid), _catalog(request))
    out: dict[str, Any] = {
        **project,
        "roles": list(ROLES_BY_LAYOUT[project["layout"]]),
        "missing_roles": svc.missing_roles(project, sources),
        "sources": [{**{k: v for k, v in s.items() if k != "probe"}, "probe": _probe_summary(s.get("probe"))} for s in sources],
        "job": job,
        "transcript": await svc.store.transcript_summary(pid),
        "proxies": {s["role"]: svc.proxy_path(pid, s).is_file() for s in sources},
    }
    if project.get("sync_source") == "assumed_zero":
        note = {"reason": "video_sync_uncertain", "detail": "The offset was set to 0."}
        annotate_remediation([note], _catalog(request), signal_keys=("reason",), error_keys=("detail",))
        out["sync_note"] = note
    return out


@router.patch("/projects/{pid}")
async def rename_project(request: Request, pid: str, body: RenameBody) -> dict[str, Any]:
    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await svc.store.rename_project(pid, body.title.strip())  # type: ignore[return-value]


@router.delete("/projects/{pid}")
async def delete_project(request: Request, pid: str) -> dict[str, Any]:
    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    result = await svc.delete_project(project)
    return {"ok": True, "id": pid, **result}


async def _wait_until_idle(svc: Any, pid: str, seconds: float) -> None:
    """Give a cancelled job up to ``seconds`` to stop (its own poll ends it
    within about half a second)."""
    deadline = asyncio.get_running_loop().time() + max(0.0, seconds)
    while await svc.store.active_job(pid) is not None and asyncio.get_running_loop().time() < deadline:
        await asyncio.sleep(0.2)


@router.put("/projects/{pid}/sources/{role}")
async def upload_source(request: Request, pid: str, role: str, filename: str, replace: bool = False,
                        recording_ms: int | None = None):
    from agntspace.video.edit_service import UploadRefused

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    declared = request.headers.get("content-length")
    if recording_ms is not None and (recording_ms <= 0 or project["layout"] != "two_files" or replace):
        raise HTTPException(status_code=400, detail="Use a positive recording length and an empty screen or camera slot.")
    if replace:
        active = await svc.store.active_job(pid)
        if active is not None:
            await svc.cancel(active["id"])
            await _wait_until_idle(svc, pid, float((svc.config().get("ingest") or {}).get("cancel_wait_seconds") or 10))
    try:
        source = await svc.receive_upload(project, role, filename, request.stream(),
                                          declared_size=int(declared) if declared and declared.isdigit() else None,
                                          replace=replace, recording_ms=recording_ms)
    except UploadRefused as exc:
        return _refusal(request, exc.status, exc.reason, exc.detail, exc.extra)
    await _emit(request, "user", "video_source_imported",
                f"Imported the {role} recording {source['original_name']} into {project['title']}",
                {"project": pid, "role": role, "size_bytes": source["size_bytes"], "file": source["original_name"], "replaced": replace})
    if not project.get("title"):
        stem = Path(source["original_name"]).stem.strip()
        if stem:
            project = await svc.store.rename_project(pid, stem[:200]) or project
    job = None
    ingest_note = None
    sources = await svc.store.sources(pid)
    if not svc.missing_roles(project, sources):
        try:
            job = await svc.start_ingest(pid)
        except UploadRefused as exc:
            # A cancelled job still finishing: the file is in, preparing starts
            # from the Sources tab's Start button (or `video-edit ingest`).
            ingest_note = {"reason": exc.reason, "detail": exc.detail}
            annotate_remediation([ingest_note], _catalog(request), signal_keys=("reason",), error_keys=("detail",))
    return {"source": source, "job": job, "ingest_note": ingest_note, "missing_roles": svc.missing_roles(project, sources)}


@router.post("/projects/{pid}/ingest")
async def start_ingest(request: Request, pid: str):  # noqa: ANN201
    from agntspace.video.edit_service import UploadRefused

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    missing = svc.missing_roles(project, await svc.store.sources(pid))
    if missing:
        raise HTTPException(status_code=400, detail=f"Import the {', '.join(missing)} recording first.")
    try:
        job = await svc.start_ingest(pid)
    except UploadRefused as exc:
        return _refusal(request, exc.status, exc.reason, exc.detail, exc.extra)
    return {"job": job}


@router.get("/projects/{pid}/jobs/{job_id}")
async def get_job(request: Request, pid: str, job_id: str) -> dict[str, Any]:
    svc = _svc(request)
    job = await svc.store.get_job(job_id)
    if job is None or job["video_project_id"] != pid:
        raise HTTPException(status_code=404, detail=f"No job {job_id!r} for {pid!r}.")
    return annotate_job(job, _catalog(request))  # type: ignore[return-value]


@router.post("/projects/{pid}/jobs/{job_id}/cancel")
async def cancel_job(request: Request, pid: str, job_id: str) -> dict[str, Any]:
    svc = _svc(request)
    job = await svc.store.get_job(job_id)
    if job is None or job["video_project_id"] != pid:
        raise HTTPException(status_code=404, detail=f"No job {job_id!r} for {pid!r}.")
    return {"job": await svc.cancel(job_id)}


@router.get("/projects/{pid}/transcript")
async def get_transcript(request: Request, pid: str, start_ms: int | None = None, end_ms: int | None = None,
                         limit: int = 500, offset: int = 0) -> dict[str, Any]:
    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await transcript_window(svc, pid, start_ms=start_ms, end_ms=end_ms,
                                   limit=max(1, min(int(limit), 2000)), offset=max(0, int(offset)))


async def _source_or_404(svc: Any, pid: str, role: str) -> dict[str, Any]:
    source = await svc.store.get_source(pid, role)
    if source is None:
        raise HTTPException(status_code=404, detail=f"No {role} recording in {pid!r}.")
    return source


@router.get("/projects/{pid}/media/{role}/proxy")
async def get_proxy(request: Request, pid: str, role: str) -> FileResponse:
    svc = _svc(request)
    source = await _source_or_404(svc, pid, role)
    path = svc.proxy_path(pid, source)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="The preview copy is not ready yet.")
    return FileResponse(str(path), media_type="video/mp4", headers={"Cache-Control": "private, max-age=300"})


@router.get("/projects/{pid}/media/{role}/frame")
async def get_frame(request: Request, pid: str, role: str, t_ms: int = 1000):  # noqa: ANN201
    from agntspace.video.edit_service import IngestFailure

    svc = _svc(request)
    source = await _source_or_404(svc, pid, role)
    try:
        path = await svc.frame(pid, source, max(0, int(t_ms)))
    except IngestFailure as exc:
        return _refusal(request, 422, exc.reason, exc.detail)
    return FileResponse(str(path), media_type="image/jpeg")


@router.get("/projects/{pid}/waveform")
async def get_waveform(request: Request, pid: str):  # noqa: ANN201
    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    role = "camera" if project["layout"] == "two_files" else "combined"
    source = await _source_or_404(svc, pid, role)
    path = svc.waveform_path(pid, source)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="The waveform is not ready yet.")
    return FileResponse(str(path), media_type="application/json")


@router.get("/projects/{pid}/voice-preview")
async def get_voice_preview(request: Request, pid: str, level: str = "light", at_ms: int = 0,
                            variant: str = "cleaned"):  # noqa: ANN201
    """A short clip of the speech as recorded or with a cleanup level, to
    listen before choosing (VID1-18)."""
    from agntspace.video.edit_service import IngestFailure
    from agntspace.video.voice import VoiceCleanupError, preview

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    role = "camera" if project["layout"] == "two_files" else "combined"
    source = await _source_or_404(svc, pid, role)
    try:
        path = await preview(svc, pid, source, level=level, at_ms=at_ms, variant=variant)
    except VoiceCleanupError as exc:
        return _refusal(request, 400, exc.reason, exc.detail)
    except IngestFailure as exc:
        return _refusal(request, 422, exc.reason, exc.detail)
    return FileResponse(str(path), media_type="audio/mp4")


@router.put("/projects/{pid}/camera-box")
async def set_camera_box(request: Request, pid: str, body: CameraBoxBody) -> dict[str, Any]:
    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    if project["layout"] != "one_file":
        raise HTTPException(status_code=400, detail="Only a one-file recording has a camera box to mark.")
    box = {"x": body.x, "y": body.y, "w": min(body.w, 1.0 - body.x), "h": min(body.h, 1.0 - body.y)}
    previous = project.get("camera_box")
    await svc.store.set_camera_box(pid, box, "user")
    # Rule 27: the person placing the box corrects the suggestion; the next
    # project's suggestion reads it back (VideoEditStore.suggest_camera_box).
    await _emit(request, "user_override", "video_camera_box_set",
                f"Marked the camera box in {project['title']}",
                {"project": pid, "box": box, "suggested": previous, "suggested_from": project.get("camera_box_source")})
    return await svc.store.get_project(pid)  # type: ignore[return-value]


@router.put("/projects/{pid}/sync-offset")
async def set_sync_offset(request: Request, pid: str, body: SyncBody) -> dict[str, Any]:
    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    if project["layout"] != "two_files":
        raise HTTPException(status_code=400, detail="Only a two-file recording has a sync offset.")
    await svc.store.set_sync(pid, body.offset_ms, "user")
    return await svc.store.get_project(pid)  # type: ignore[return-value]


# ── the edit list (VID1-02) ───────────────────────────────────────────────

class EditOpsBody(BaseModel):
    base_revision: int | None = None
    ops: list[dict[str, Any]] = Field(..., min_length=1, max_length=500)


class EditMoveBody(BaseModel):
    base_revision: int | None = None


async def edit_state(svc: Any, pid: str) -> dict[str, Any]:
    """The head edit with computed times; the route, the CLI and
    ``get_video_edit`` share it (Rule 25)."""
    return await svc.edit_list.state(pid)


def _edit_refusal(request: Request, exc: Exception) -> JSONResponse:
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.edit_ops import EditOpError
    from agntspace.video.edit_store import EditConflict

    if isinstance(exc, EditConflict):
        return _refusal(request, 409, "video_edit_conflict",
                        "The edit changed while this change was being made.", {"head_revision": exc.head})
    if isinstance(exc, NoTranscript):
        return _refusal(request, 409, "video_edit_no_transcript",
                        "This recording has no transcript yet; prepare it first.")
    if isinstance(exc, EditOpError):
        return _refusal(request, 400, exc.reason, exc.detail)
    return _refusal(request, 409, "video_edit_nothing_to_move", str(exc))


@router.get("/projects/{pid}/edit")
async def get_edit(request: Request, pid: str):  # noqa: ANN201
    from agntspace.video.edit_list import NoTranscript

    svc = _svc(request)
    await _project_or_404(svc, pid)
    try:
        return await edit_state(svc, pid)
    except NoTranscript as exc:
        return _edit_refusal(request, exc)


@router.get("/projects/{pid}/edit/revisions")
async def list_edit_revisions(request: Request, pid: str, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await svc.store.list_revisions(pid, limit=max(1, min(limit, 200)), offset=max(0, offset))


@router.get("/projects/{pid}/edit/revisions/{revision}")
async def get_edit_revision(request: Request, pid: str, revision: int):  # noqa: ANN201
    """One revision of the history with its cuts (the history inspector)."""
    from agntspace.video.edit_list import NoTranscript

    svc = _svc(request)
    await _project_or_404(svc, pid)
    try:
        return await svc.edit_list.revision_view(pid, revision)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"No revision {revision} in {pid!r}.") from None
    except NoTranscript as exc:
        return _edit_refusal(request, exc)


class RestoreRevisionBody(BaseModel):
    base_revision: int | None = None
    revision: int = Field(ge=1)


@router.post("/projects/{pid}/edit/restore-revision")
async def restore_edit_revision(request: Request, pid: str, body: RestoreRevisionBody):  # noqa: ANN201
    """Make an earlier version of the edit the current one, as a new revision."""
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.edit_store import EditConflict

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await svc.edit_list.restore_revision(pid, base_revision=body.base_revision, revision=body.revision)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"No revision {body.revision} in {pid!r}.") from None
    except (EditConflict, NoTranscript) as exc:
        return _edit_refusal(request, exc)
    await _emit(request, "user", "video_edit_version_restored",
                f"Went back to revision {body.revision} of the edit of {project['title']}",
                {"project": pid, "revision": body.revision, "head_revision": out["head_revision"]})
    return out


def _ops_summary(ops: list[dict[str, Any]]) -> tuple[str, str]:
    kinds = sorted({str(op.get("op")) for op in ops})
    if kinds == ["restore"]:
        return "video_cut_restored", "Restored cut words in a recording"
    if kinds == ["recut"]:
        return "video_cut_recut", "Cut words again in a recording"
    if kinds == ["cut"]:
        return "video_cut_made", "Cut words from a recording"
    if kinds == ["adjust_cut"]:
        return "video_cut_adjusted", "Moved the edge of a cut in a recording"
    if kinds and set(kinds) <= {"move_passage", "reset_order"}:
        return "video_passage_moved", "Changed the order of passages in a recording"
    if kinds == ["set_camera_box"]:
        return "video_camera_box_moved", "Moved the camera box in a recording"
    if kinds == ["set_audio"]:
        return "video_voice_cleanup_set", "Changed the voice cleanup of a recording"
    if kinds == ["add_overlay"]:
        return "video_overlay_added", "Added a visual to a recording"
    if kinds == ["remove_overlay"]:
        return "video_overlay_removed", "Removed a visual from a recording"
    if kinds == ["restore_overlay"]:
        return "video_overlay_restored", "Restored a visual in a recording"
    if kinds == ["update_overlay"]:
        return "video_overlay_changed", "Changed a visual in a recording"
    if kinds == ["add_effect"]:
        return "video_effect_added", "Added a footage effect to a recording"
    if kinds == ["remove_effect"]:
        return "video_effect_removed", "Removed a footage effect from a recording"
    if kinds == ["restore_effect"]:
        return "video_effect_restored", "Restored a footage effect in a recording"
    if kinds == ["update_effect"]:
        return "video_effect_changed", "Changed a footage effect in a recording"
    if kinds and all(k.endswith("_layout") for k in kinds):
        return "video_layout_changed", "Changed the layout of a recording"
    return "video_edit_changed", "Changed the edit of a recording"


@router.post("/projects/{pid}/edit/ops")
async def apply_edit_ops(request: Request, pid: str, body: EditOpsBody):  # noqa: ANN201
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.edit_ops import EditOpError
    from agntspace.video.edit_store import EditConflict

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await svc.edit_list.apply(pid, base_revision=body.base_revision, ops=body.ops, author="user")
    except (EditConflict, NoTranscript, EditOpError) as exc:
        return _edit_refusal(request, exc)
    action, summary = _ops_summary(body.ops)
    details = {"project": pid, "revision": out["head_revision"], "ops": [op.get("op") for op in body.ops],
               "corrections": out.get("corrections_recorded", 0), "edited_ms": out["edited_ms"],
               "overlay_corrections": out.get("overlay_corrections_recorded", 0),
               "effect_corrections": out.get("effect_corrections_recorded", 0)}
    if out.get("effect_corrections_recorded"):
        # Removing, restoring or changing an effect or layout the agent
        # suggested is a correction (Rule 27): video/visual_learning.py reads
        # it back and propose_video_effects refuses the same type there.
        await _emit(request, "user_override", "video_effect_corrected",
                    f"Corrected the suggested effects of {project['title']}", {**details, "change": action})
    elif out.get("overlay_corrections_recorded"):
        # Removing, restoring or changing a visual the agent suggested, or
        # adding one the draft missed, is a correction (Rule 27):
        # video/visual_learning.py reads it back into the next draft.
        await _emit(request, "user_override", "video_overlay_corrected",
                    f"Corrected the suggested visuals of {project['title']}", {**details, "change": action})
    elif out.get("corrections_recorded"):
        # A restore or re-cut of a suggested cut, or cutting words the draft
        # kept, is a correction (Rule 27): video/cut_learning.py reads it back.
        await _emit(request, "user_override", "video_cut_corrected",
                    f"Corrected the suggested cut of {project['title']}", {**details, "change": action})
    else:
        await _emit(request, "user", action, f"{summary} ({project['title']})", details)
    return out


# ── Review: directing the editor (VID1-04) ───────────────────────────────


class ReviewCommentBody(BaseModel):
    time_ms: int = Field(..., ge=0)
    x: float | None = None
    y: float | None = None
    body: str = Field(..., max_length=4000)
    voice: bool = False


class ReviewCommentPatch(BaseModel):
    body: str | None = Field(None, max_length=4000)
    target_kind: str | None = None
    target_id: str | None = None


def _review_refusal(request: Request, exc: Exception) -> JSONResponse:
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.review import ReviewError

    if isinstance(exc, ReviewError):
        return _refusal(request, exc.status, exc.reason, exc.detail)
    if isinstance(exc, NoTranscript):
        return _refusal(request, 409, "video_edit_no_transcript", "This recording has no transcript yet; prepare it first.")
    raise exc


@router.get("/projects/{pid}/review")
async def get_review(request: Request, pid: str, limit: int = 200,
                     offset: int = 0):  # noqa: ANN201
    """The comments in time order with their targets, and the latest request."""
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.review import ReviewService

    svc = _svc(request)
    await _project_or_404(svc, pid)
    try:
        page = await ReviewService(svc).page(pid, limit=max(1, min(int(limit), 500)), offset=max(0, int(offset)))
    except NoTranscript as exc:
        return _review_refusal(request, exc)
    if page.get("request") and page["request"].get("job"):
        page["request"]["job"] = annotate_job(page["request"]["job"], _catalog(request))
    return page


@router.post("/projects/{pid}/review/comments")
async def add_review_comment(request: Request, pid: str, body: ReviewCommentBody):  # noqa: ANN201
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.review import ReviewError, ReviewService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await ReviewService(svc).add_comment(pid, time_ms=body.time_ms, x=body.x, y=body.y, body=body.body,
                                                  voice=body.voice)
    except (ReviewError, NoTranscript) as exc:
        return _review_refusal(request, exc)
    await _emit(request, "user", "video_review_commented", f"Pinned a comment on {project['title']}",
                {"project": pid, "comment": out["id"], "time_ms": body.time_ms, "spoken": body.voice,
                 "about": out["target_kind"]})
    return out


@router.patch("/projects/{pid}/review/comments/{cid}")
async def change_review_comment(request: Request, pid: str, cid: str, body: ReviewCommentPatch):  # noqa: ANN201
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.review import ReviewError, ReviewService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await ReviewService(svc).update_comment(pid, cid, body=body.body, target_kind=body.target_kind,
                                                      target_id=body.target_id)
    except (ReviewError, NoTranscript) as exc:
        return _review_refusal(request, exc)
    if out.get("target_corrected"):
        # Moving a comment to another target corrects the resolver (Rule 27):
        # video/review.py reorders which kind wins next time in this language.
        await _emit(request, "user_override", "video_review_target_corrected",
                    f"Corrected what a comment on {project['title']} is about",
                    {"project": pid, "comment": cid, "to": out["target_kind"]})
    else:
        await _emit(request, "user", "video_review_comment_changed", f"Changed a comment on {project['title']}",
                    {"project": pid, "comment": cid})
    return out


@router.delete("/projects/{pid}/review/comments/{cid}")
async def delete_review_comment(request: Request, pid: str, cid: str):  # noqa: ANN201
    from agntspace.video.review import ReviewError, ReviewService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        await ReviewService(svc).delete_comment(pid, cid)
    except ReviewError as exc:
        return _review_refusal(request, exc)
    await _emit(request, "user", "video_review_comment_deleted", f"Deleted a comment on {project['title']}",
                {"project": pid, "comment": cid}, importance="low")
    return {"deleted": cid}


@router.post("/projects/{pid}/review/send")
async def send_review(request: Request, pid: str):  # noqa: ANN201
    """The open comments to the editor as one request (a ``video_revise`` job)."""
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.review import ReviewError, ReviewService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await ReviewService(svc).send(pid)
    except (ReviewError, NoTranscript) as exc:
        return _review_refusal(request, exc)
    await _emit(request, "user", "video_review_sent", f"Sent {out['sent']} comment(s) to the editor ({project['title']})",
                {"project": pid, "request": out["request"]["id"] if out.get("request") else None, "sent": out["sent"]})
    return JSONResponse(out, status_code=202)


@router.post("/projects/{pid}/edit/undo")
async def undo_edit(request: Request, pid: str, body: EditMoveBody):  # noqa: ANN201
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.edit_store import EditConflict

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await svc.edit_list.undo(pid, base_revision=body.base_revision)
    except (EditConflict, NoTranscript, ValueError) as exc:
        return _edit_refusal(request, exc)
    await _emit(request, "user", "video_edit_undone", f"Undid an edit in {project['title']}",
                {"project": pid, "revision": out["head_revision"]})
    return out


@router.post("/projects/{pid}/edit/redo")
async def redo_edit(request: Request, pid: str, body: EditMoveBody):  # noqa: ANN201
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.edit_store import EditConflict

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await svc.edit_list.redo(pid, base_revision=body.base_revision)
    except (EditConflict, NoTranscript, ValueError) as exc:
        return _edit_refusal(request, exc)
    await _emit(request, "user", "video_edit_redone", f"Redid an edit in {project['title']}",
                {"project": pid, "revision": out["head_revision"]})
    return out


@router.post("/projects/{pid}/cut-draft")
async def request_cut_draft(request: Request, pid: str):  # noqa: ANN201
    """Run the first cut again on the current head (spec 3, Re-draft). It never
    removes a cut the person made or a restore they did."""
    from agntspace.video.cut_draft import CutDraftService
    from agntspace.video.edit_list import NoTranscript

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        job = await CutDraftService(svc).request(pid)
    except NoTranscript as exc:
        return _edit_refusal(request, exc)
    await _emit(request, "user", "video_cut_draft_requested", f"Asked for a new first cut of {project['title']}",
                {"project": pid, "job": job["id"]})
    return {"job": annotate_job(job, _catalog(request))}


@router.get("/projects/{pid}/cut-draft")
async def get_cut_draft(request: Request, pid: str) -> dict[str, Any]:
    """The latest draft job: queued, running (dead air / agent), completed or
    failed with its explanation."""
    svc = _svc(request)
    await _project_or_404(svc, pid)
    return {"job": annotate_job(await svc.store.latest_job(pid, kind="cut_draft"), _catalog(request))}


# ── visuals (VID1-03) ─────────────────────────────────────────────────────


def _vault_root(svc: Any) -> Any:
    return getattr(svc._paths, "root_dir", None) if getattr(svc, "_paths", None) is not None else None


def templates_page(svc: Any) -> dict[str, Any]:
    """The template catalogue; the route, the CLI and ``list_video_templates``
    share it (Rule 25). Bounded by the library, so never paged."""
    from agntspace.video.templates import catalogue

    items = catalogue(svc.edit_list.templates())
    return {"items": items, "total": len(items), "has_more": False}


@router.get("/templates")
async def list_templates(request: Request) -> dict[str, Any]:
    return templates_page(_svc(request))


@router.get("/projects/{pid}/overlays/{oid}/composition")
async def get_overlay_composition(request: Request, pid: str, oid: str):  # noqa: ANN201
    """The linted composition HTML of one overlay, for the live preview: the
    same document the render draws, sandboxed by the same CSP (spec 7)."""
    from fastapi.responses import HTMLResponse

    from agntspace.video import brand_kit, composition
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.templates import TemplateParamError, validate_params

    svc = _svc(request)
    await _project_or_404(svc, pid)
    try:
        state = await edit_state(svc, pid)
    except NoTranscript as exc:
        return _edit_refusal(request, exc)
    ov = next((o for o in state["overlays"] if o["id"] == oid), None)
    if ov is None:
        raise HTTPException(status_code=404, detail=f"No overlay {oid!r} in {pid!r}.")
    spec = svc.edit_list.templates().get(ov["template"])
    if spec is None:
        return _refusal(request, 409, "video_overlay_bad_template", f"The template {ov['template']!r} does not exist.")
    try:
        params = validate_params(spec, ov.get("params") or {})
    except TemplateParamError as exc:
        return _refusal(request, 409, "video_overlay_bad_params", exc.detail)
    kit = brand_kit.load(_vault_root(svc))
    fragment, _ = composition.fill(spec, params)
    problems = composition.lint(fragment, kit, composition.lint_config(getattr(svc, "_skills", None)))
    if problems:
        return _refusal(request, 409, "video_overlay_lint_failed", problems[0]["detail"], {"lint": problems})
    if ov.get("start_ms") is not None and ov.get("end_ms") is not None:
        duration = int(ov["end_ms"]) - int(ov["start_ms"])
    else:
        duration = int(spec.default_ms)
    fps = int((svc.edit_list.config().get("render") or {}).get("frame_rate") or 30)
    from agntspace.video.assets import AssetService, asset_ids_in

    ids = asset_ids_in([ov], svc.edit_list.templates())
    uris = await AssetService(svc).data_uris(ids) if ids else {}
    doc = composition.build(spec, params, kit, duration_ms=duration, fps=fps, lang=state["language"] or "en",
                            seed=composition.overlay_seed(ov["id"]), assets=uris)
    return HTMLResponse(doc, headers={"Content-Security-Policy": composition.CSP, "X-Content-Type-Options": "nosniff",
                                      "Cache-Control": "no-store"})


@router.post("/projects/{pid}/visuals-draft")
async def request_visuals_draft(request: Request, pid: str):  # noqa: ANN201
    """Ask the Video Producer to suggest the visuals (spec 5). It never touches
    an overlay the person made or removed."""
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.visuals_draft import VisualsDraftService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        job = await VisualsDraftService(svc).request(pid)
    except NoTranscript as exc:
        return _edit_refusal(request, exc)
    await _emit(request, "user", "video_visuals_draft_requested", f"Asked for suggested visuals for {project['title']}",
                {"project": pid, "job": job["id"]})
    return {"job": annotate_job(job, _catalog(request))}


@router.get("/projects/{pid}/visuals-draft")
async def get_visuals_draft(request: Request, pid: str) -> dict[str, Any]:
    """The latest visuals job: queued, running, completed or failed with its explanation."""
    from agntspace.video.visuals_draft import VisualsDraftService

    svc = _svc(request)
    await _project_or_404(svc, pid)
    return {"job": annotate_job(await VisualsDraftService(svc).latest(pid), _catalog(request))}


def brand_kit_view(svc: Any) -> dict[str, Any]:
    from agntspace.video import brand_kit

    kit = brand_kit.load(_vault_root(svc))
    return {"kit": brand_kit.editable(kit), "limits": kit.get("limits") or {}}


@router.get("/brand-kit")
async def get_brand_kit(request: Request) -> dict[str, Any]:
    return brand_kit_view(_svc(request))


@router.put("/brand-kit")
async def set_brand_kit(request: Request, body: dict[str, Any]):  # noqa: ANN201
    """Change the person's brand kit: only the sections sent, checked before
    anything is written (spec 4)."""
    from agntspace.video import brand_kit

    svc = _svc(request)
    root = _vault_root(svc)
    if root is None:
        raise HTTPException(status_code=503, detail="No vault is open.")
    try:
        await brand_kit.save(root, body, writer=getattr(svc, "_writer", None))
    except brand_kit.BrandKitError as exc:
        return _refusal(request, 400, "video_brand_kit_invalid", exc.detail)
    await _emit(request, "user", "video_brand_kit_set", "Changed the brand kit of their videos",
                {"sections": sorted(body)})
    return brand_kit_view(svc)


def effect_types_page(svc: Any) -> dict[str, Any]:
    """The footage effect types with their settings and limits (VID1-16);
    the route, the CLI and the inspector read it. Bounded by the engine's
    four types, so never paged."""
    rules = svc.edit_list.effect_rules()
    items = [{"type": name, "params": (spec or {}).get("params") or {}}
             for name, spec in (rules.get("types") or {}).items()]
    return {"items": items, "total": len(items), "has_more": False, "min_region": rules.get("min_region")}


@router.get("/effects")
async def list_effect_types(request: Request) -> dict[str, Any]:
    return effect_types_page(_svc(request))


@router.get("/projects/{pid}/activity")
async def get_screen_activity(request: Request, pid: str, start_ms: int | None = None,
                              end_ms: int | None = None) -> dict[str, Any]:
    """Where the screen changed (VID1-16 spec 8), built on first use and cached."""
    from agntspace.video.activity import screen_activity

    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await screen_activity(svc, pid, start_ms=start_ms, end_ms=end_ms)


# ── privacy review (VID1-16 spec 7) ───────────────────────────────────────


async def privacy_view(svc: Any, pid: str, catalog: Any) -> dict[str, Any]:
    """The review state, its job and its findings; the route, the CLI and
    ``get_video_privacy_review`` share it (Rule 25). Bounded by the review's
    frame cap, so never paged."""
    from agntspace.video.privacy import PrivacyReviewService

    view = await PrivacyReviewService(svc).state(pid)
    view["job"] = annotate_job(view["job"], catalog)
    return view


@router.post("/projects/{pid}/privacy-review")
async def request_privacy_review(request: Request, pid: str):  # noqa: ANN201
    """Read the text on the screen in the kept parts and list what may be
    private (spec 7). Nothing is blurred without the person's decision."""
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.privacy import PrivacyReviewService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        job = await PrivacyReviewService(svc).request(pid)
    except NoTranscript as exc:
        return _edit_refusal(request, exc)
    await _emit(request, "user", "video_privacy_review_requested",
                f"Started the privacy review of {project['title']}", {"project": pid, "job": job["id"]})
    return {"job": annotate_job(job, _catalog(request))}


@router.get("/projects/{pid}/privacy-review")
async def get_privacy_review(request: Request, pid: str) -> dict[str, Any]:
    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await privacy_view(svc, pid, _catalog(request))


class PrivacyDecisionBody(BaseModel):
    action: str = Field(pattern="^(blur|keep)$")


@router.post("/projects/{pid}/privacy-review/findings/{fid}/decide")
async def decide_privacy_finding(request: Request, pid: str, fid: str, body: PrivacyDecisionBody):  # noqa: ANN201
    """Blur it (a blur effect on those words) or Keep (this text may be shown
    here; not asked again in this project)."""
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.edit_ops import EditOpError
    from agntspace.video.edit_store import EditConflict
    from agntspace.video.privacy import PrivacyReviewService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await PrivacyReviewService(svc).decide(pid, fid, body.action)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"No privacy finding {fid!r} in {pid!r}.") from None
    except (EditConflict, NoTranscript, EditOpError) as exc:
        return _edit_refusal(request, exc)
    finding = out["finding"] or {}
    details = {"project": pid, "finding": fid, "kind": finding.get("kind"), "masked": finding.get("masked")}
    if body.action == "keep":
        # Keeping flagged text is the person's correction of the review
        # (Rule 27): video/privacy.py reads kept text back and does not flag
        # it again in this project.
        await _emit(request, "user_override", "video_privacy_kept",
                    f"Kept a flagged {finding.get('kind')} on screen in {project['title']}",
                    {**details, "same_text": out.get("kept", 1)})
    else:
        await _emit(request, "user", "video_privacy_blurred",
                    f"Blurred a flagged {finding.get('kind')} on screen in {project['title']}",
                    {**details, "effect": out.get("effect_id")})
    return {"finding": finding, "effect_id": out.get("effect_id"), "review": await privacy_view(svc, pid, _catalog(request))}


# ── quality gate (VID1-08) ────────────────────────────────────────────────


async def quality_view(svc: Any, pid: str, catalog: Any) -> dict[str, Any]:
    """The gate's state, its last run, its findings and its statement; the
    route, the CLI and ``get_video_quality`` share it (Rule 25). Bounded by
    one run's findings (the vision pass is capped in YAML), so never paged."""
    from agntspace.video.quality_service import QualityService

    view = await QualityService(svc).state(pid)
    view["job"] = annotate_job(view["job"], catalog)
    return view


@router.get("/quality/rules")
async def list_quality_rules(request: Request) -> dict[str, Any]:
    """The craft rulebook: each rule, how it is checked, and its source."""
    from agntspace.video.quality_service import QualityService

    return QualityService(_svc(request)).rules_page()


@router.post("/projects/{pid}/quality")
async def request_quality_check(request: Request, pid: str):  # noqa: ANN201
    """Check the current draft: keyframe geometry, contrast on the real
    footage, facts with an origin, and a sparse vision pass if allowed."""
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.quality_service import QualityService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        job = await QualityService(svc).request(pid)
    except NoTranscript as exc:
        return _edit_refusal(request, exc)
    await _emit(request, "user", "video_quality_check_requested",
                f"Asked for a quality check of {project['title']}", {"project": pid, "job": job["id"]})
    return {"job": annotate_job(job, _catalog(request))}


@router.get("/projects/{pid}/quality")
async def get_quality(request: Request, pid: str) -> dict[str, Any]:
    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await quality_view(svc, pid, _catalog(request))


class QualityDismissBody(BaseModel):
    reason: str = Field(default="", max_length=500)


@router.post("/projects/{pid}/quality/findings/{fid}/dismiss")
async def dismiss_quality_finding(request: Request, pid: str, fid: str, body: QualityDismissBody):  # noqa: ANN201
    """The person says this finding is wrong or does not matter here. The
    same rule is not raised again on the same item; a changed item is
    checked fresh."""
    from agntspace.video.quality_service import QualityService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await QualityService(svc).dismiss(pid, fid, body.reason)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"No quality finding {fid!r} in {pid!r}.") from None
    f = out["finding"]
    # Dismissing is the person correcting the gate (Rule 27): the gate reads
    # its dismissals back and does not raise the same rule on the same item.
    await _emit(request, "user_override", "video_quality_finding_dismissed",
                f"Dismissed a {f['rule']} finding in {project['title']}",
                {"project": pid, "finding": fid, "rule": f["rule"], "item_id": f["item_id"], "reason": body.reason})
    return {"finding": f, "quality": await quality_view(svc, pid, _catalog(request))}


@router.post("/projects/{pid}/quality/findings/{fid}/restore")
async def restore_quality_finding(request: Request, pid: str, fid: str):  # noqa: ANN201
    from agntspace.video.quality_service import QualityService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await QualityService(svc).restore(pid, fid)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"No quality finding {fid!r} in {pid!r}.") from None
    f = out["finding"]
    await _emit(request, "user", "video_quality_finding_restored",
                f"Restored a {f['rule']} finding in {project['title']}",
                {"project": pid, "finding": fid, "rule": f["rule"], "item_id": f["item_id"]})
    return {"finding": f, "quality": await quality_view(svc, pid, _catalog(request))}


# ── renders (VID1-02 spec 5 and 7) ────────────────────────────────────────
# Under /video/renders/{pid}, not /video/projects/{pid}/renders: the contract
# middleware maps a route by a plain path prefix, so a separate prefix is how
# render_video can own these while edit_video owns the projects routes.


class RenderBody(BaseModel):
    revision: int | None = Field(default=None, ge=0)
    # VID1-06: the picture shape and whether to export the timeline package.
    aspect: str | None = None
    package: bool = False


def _render_svc(svc: Any) -> Any:
    from agntspace.video.render_service import RenderService

    return RenderService(svc)


async def renders_page(svc: Any, pid: str, catalog: Any, *, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    """Renders with their job and the explanation of a failure — the route
    and ``render_video_edit``'s answer share it (Rule 25)."""
    page = await _render_svc(svc).page(pid, limit=limit, offset=offset)
    for row in page["items"]:
        annotate_job(row.get("job"), catalog)
        for check in (row.get("verification") or {}).get("checks") or []:
            if not check.get("ok") and check.get("reason"):
                annotate_remediation([check], catalog, signal_keys=("reason",), error_keys=("detail",))
    return page


def _render_refusal(request: Request, exc: Exception) -> JSONResponse:
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.render_service import RenderRefused

    if isinstance(exc, RenderRefused):
        return _refusal(request, exc.status, exc.reason, exc.detail, exc.extra)
    if isinstance(exc, NoTranscript):
        return _refusal(request, 409, "video_edit_no_transcript", "This recording has no transcript yet; prepare it first.")
    raise exc


@router.post("/renders/{pid}")
async def start_render(request: Request, pid: str, body: RenderBody | None = None):  # noqa: ANN201
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.render_service import RenderRefused

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await _render_svc(svc).request(pid, (body.revision if body else None),
                                             {"aspect": body.aspect, "package": body.package} if body else None)
    except (RenderRefused, NoTranscript) as exc:
        return _render_refusal(request, exc)
    await _emit(request, "user", "video_render_started", f"Started a render of {project['title']}",
                {"project": pid, "render": out["render"]["id"], "revision": out["render"]["revision"]})
    return JSONResponse(status_code=202, content=out)


@router.get("/renders/{pid}")
async def list_renders(request: Request, pid: str, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await renders_page(svc, pid, _catalog(request), limit=max(1, min(limit, 200)), offset=max(0, offset))


async def _render_or_404(svc: Any, pid: str, rid: str) -> dict[str, Any]:
    row = await svc.store.get_render(rid)
    if row is None or row["video_project_id"] != pid:
        raise HTTPException(status_code=404, detail=f"No render {rid!r} for {pid!r}.")
    return row


@router.get("/renders/{pid}/{rid}/file")
async def get_render_file(request: Request, pid: str, rid: str) -> FileResponse:
    """The MP4, with byte ranges (a player seeks with them). A render that
    did not pass verification is still served, so it can be inspected; the
    list says it is unverified."""
    svc = _svc(request)
    row = await _render_or_404(svc, pid, rid)
    path = _render_svc(svc).paths(row)["mp4"]
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="This render has no file (it is still running, was stopped, or failed).")
    return FileResponse(str(path), media_type="video/mp4", filename=path.name, content_disposition_type="inline")


@router.get("/renders/{pid}/{rid}/captions.{fmt}")
async def get_render_captions(request: Request, pid: str, rid: str, fmt: str) -> FileResponse:
    if fmt not in ("srt", "vtt"):
        raise HTTPException(status_code=404, detail="Captions come as .srt or .vtt.")
    svc = _svc(request)
    row = await _render_or_404(svc, pid, rid)
    path = _render_svc(svc).paths(row)[fmt]
    if path is None or not path.is_file():
        raise HTTPException(status_code=404, detail="This render has no captions file.")
    media = "text/vtt" if fmt == "vtt" else "application/x-subrip"
    return FileResponse(str(path), media_type=media, filename=path.name)


@router.get("/renders/{pid}/{rid}/package.zip")
async def get_render_package(request: Request, pid: str, rid: str):  # noqa: ANN201
    """The timeline package of a render (VID1-06) as one zip: the OTIO and
    FCPXML timelines, the overlays with transparency and the chapters."""
    import io
    import zipfile

    from fastapi.responses import Response

    svc = _svc(request)
    row = await _render_or_404(svc, pid, rid)
    folder = _render_svc(svc).paths(row).get("package")
    if folder is None or not folder.is_dir():
        raise HTTPException(status_code=404, detail="This render has no timeline package; render again with Export timeline on.")

    def build() -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in sorted(folder.rglob("*")):
                if f.is_file():
                    zf.write(f, f"{folder.name}/{f.relative_to(folder).as_posix()}")
        return buf.getvalue()

    data = await asyncio.to_thread(build)
    return Response(data, media_type="application/zip",
                    headers={"Content-Disposition": f'attachment; filename="{folder.name}.zip"'})


@router.delete("/renders/{pid}/{rid}")
async def delete_render(request: Request, pid: str, rid: str):  # noqa: ANN201
    from agntspace.video.render_service import RenderRefused

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await _render_svc(svc).delete(pid, rid)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"No render {rid!r} for {pid!r}.") from None
    except RenderRefused as exc:
        return _render_refusal(request, exc)
    await _emit(request, "user", "video_render_deleted", f"Moved a render of {project['title']} to the trash",
                {"project": pid, "render": rid, "trashed": out["trashed"]})
    return out


# ---- VID1-17: assets and rights ---------------------------------------------


class AssetFromVaultBody(BaseModel):
    logical_path: str = Field(min_length=1, max_length=1000)
    kind: str = "image"
    terms: str = Field(default="unknown", max_length=200)
    attribution: str = Field(default="", max_length=500)


class AssetPatch(BaseModel):
    terms: str | None = Field(default=None, max_length=200)
    attribution: str | None = Field(default=None, max_length=500)
    origin: str | None = Field(default=None, max_length=500)


def _asset_refusal(request: Request, exc: Any) -> JSONResponse:
    return _refusal(request, getattr(exc, "status", 400), exc.reason, exc.detail)


@router.get("/projects/{pid}/assets")
async def list_assets(request: Request, pid: str, limit: int = 200, offset: int = 0) -> dict[str, Any]:
    """The images this project can show, with origin and terms."""
    from agntspace.video.assets import AssetService

    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await AssetService(svc).page(pid, limit=max(1, min(int(limit), 500)), offset=max(0, int(offset)))


@router.get("/projects/{pid}/assets/candidates")
async def asset_candidates(request: Request, pid: str, q: str = "", limit: int = 40) -> dict[str, Any]:
    """Images in the knowledge bases, offered before any upload."""
    from agntspace.video.assets import AssetService

    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await AssetService(svc).candidates(q, limit=max(1, min(int(limit), 200)))


@router.post("/projects/{pid}/assets")
async def upload_asset(request: Request, pid: str, filename: str, kind: str = "image", origin: str = "",
                       terms: str = "unknown", attribution: str = ""):  # noqa: ANN201
    """An image the person brings in; the body is the file."""
    from agntspace.video.assets import AssetError, AssetService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    service = AssetService(svc)
    cap = int(service.cfg().get("max_bytes") or 8_000_000)
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > cap:
        return _refusal(request, 400, "video_asset_too_large", f"An image asset can be at most {cap // 1_000_000} MB.")
    data = await request.body()
    try:
        out = await service.upload(pid, filename=filename, data=data, kind=kind, origin=origin, terms=terms,
                                   attribution=attribution)
    except AssetError as exc:
        return _asset_refusal(request, exc)
    await _emit(request, "user", "video_asset_added", f"Added the image {out['name']} to {project['title']}",
                {"project": pid, "asset": out["id"], "source": "upload", "terms": out["terms"]})
    return out


@router.post("/projects/{pid}/assets/from-vault")
async def add_asset_from_vault(request: Request, pid: str, body: AssetFromVaultBody):  # noqa: ANN201
    from agntspace.video.assets import AssetError, AssetService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await AssetService(svc).add_from_vault(pid, logical=body.logical_path, kind=body.kind, terms=body.terms,
                                                     attribution=body.attribution)
    except AssetError as exc:
        return _asset_refusal(request, exc)
    await _emit(request, "user", "video_asset_added", f"Added the image {out['name']} to {project['title']}",
                {"project": pid, "asset": out["id"], "source": "knowledge", "path": body.logical_path,
                 "terms": out["terms"]})
    return out


@router.patch("/projects/{pid}/assets/{aid}")
async def change_asset(request: Request, pid: str, aid: str, body: AssetPatch):  # noqa: ANN201
    from agntspace.video.assets import AssetError, AssetService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    service = AssetService(svc)
    row = await service.get(aid)
    if row is None or row["project"] != pid:
        return _refusal(request, 404, "video_asset_unknown", f"There is no asset {aid!r} in this project.")
    try:
        out = await service.update(aid, terms=body.terms, attribution=body.attribution, origin=body.origin)
    except AssetError as exc:
        return _asset_refusal(request, exc)
    await _emit(request, "user", "video_asset_terms_set", f"Changed the terms of {out['name']} in {project['title']}",
                {"project": pid, "asset": aid, "terms": out["terms"]})
    return out


@router.delete("/projects/{pid}/assets/{aid}")
async def delete_asset(request: Request, pid: str, aid: str):  # noqa: ANN201
    from agntspace.video.assets import AssetError, AssetService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    service = AssetService(svc)
    row = await service.get(aid)
    if row is None or row["project"] != pid:
        return _refusal(request, 404, "video_asset_unknown", f"There is no asset {aid!r} in this project.")
    try:
        out = await service.remove(aid)
    except AssetError as exc:
        return _asset_refusal(request, exc)
    await _emit(request, "user", "video_asset_removed", f"Removed the image {row['name']} from {project['title']}",
                {"project": pid, "asset": aid, "source": row["source"]}, importance="low")
    return out


@router.get("/projects/{pid}/assets/{aid}/file")
async def get_asset_file(request: Request, pid: str, aid: str) -> FileResponse:
    from agntspace.video.assets import AssetService

    svc = _svc(request)
    await _project_or_404(svc, pid)
    service = AssetService(svc)
    row = await service.get(aid)
    if row is None or row["project"] != pid:
        raise HTTPException(status_code=404, detail="No such asset")
    path = service._path(row)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="The image file is gone")
    return FileResponse(str(path))


# ---- VID1-05: learning beyond the stage loops --------------------------------


class ReviewTeachBody(BaseModel):
    note: str | None = Field(default=None, max_length=2000)


@router.post("/projects/{pid}/review/comments/{cid}/teach")
async def teach_review_comment(request: Request, pid: str, cid: str, body: ReviewTeachBody | None = None):  # noqa: ANN201
    """Turn a comment into a note for the skill that produced its target; the
    skill changes only through a reviewed revision the person approves."""
    from agntspace.video.review import ReviewError, ReviewService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await ReviewService(svc).teach(pid, cid, notes=getattr(request.app.state, "skill_notes", None),
                                             note=(body.note if body else None))
    except ReviewError as exc:
        return _review_refusal(request, exc)
    await _emit(request, "user", "video_review_taught", f"Taught a lesson from a comment on {project['title']} "
                f"to {out['skill']}", {"project": pid, **out})
    return out


@router.get("/approved-work")
async def list_approved_work(request: Request, project: str | None = None, limit: int = 100,
                             offset: int = 0) -> dict[str, Any]:
    """Visuals and effects kept through a verified render, newest first."""
    from agntspace.video.approved import ApprovedWorkService

    svc = _svc(request)
    return await ApprovedWorkService(svc).page(project=project, limit=max(1, min(int(limit), 500)),
                                              offset=max(0, int(offset)))


@router.get("/approved-work/{aid}/still")
async def get_approved_still(request: Request, aid: str) -> FileResponse:
    from agntspace.video.approved import ApprovedWorkService

    service = ApprovedWorkService(_svc(request))
    row = await service.get(aid)
    path = service.still_file(row) if row else None
    if path is None:
        raise HTTPException(status_code=404, detail="No still for this item")
    return FileResponse(str(path), media_type="image/jpeg")


@router.delete("/approved-work/{aid}")
async def delete_approved_work(request: Request, aid: str):  # noqa: ANN201
    """Forget a saved example; later drafts no longer see it."""
    from agntspace.video.approved import ApprovedWorkService

    service = ApprovedWorkService(_svc(request))
    row = await service.get(aid)
    if row is None:
        return _refusal(request, 404, "video_approved_unknown", f"There is no saved example {aid!r}.")
    out = await service.remove(aid)
    await _emit(request, "user_override", "video_approved_forgotten", f"Forgot a saved {row['kind']} example ({row['name']})",
                {"approved": aid, "project": row["project"], "kind": row["kind"], "name": row["name"]}, importance="low")
    return out


@router.get("/style-rules")
async def list_style_rules(request: Request) -> dict[str, Any]:
    """The video style rules the person made the default."""
    from agntspace.video.style_rules import active_rules

    rules = active_rules(_vault_root(_svc(request)))
    return {"items": rules, "total": len(rules), "has_more": False}  # arch:bounded-by-domain — one file of approved rules


@router.delete("/style-rules/{rule_id}")
async def delete_style_rule(request: Request, rule_id: str):  # noqa: ANN201
    from agntspace.video.style_rules import remove_rule

    svc = _svc(request)
    root = _vault_root(svc)
    if root is None or not await remove_rule(root, rule_id, writer=getattr(request.app.state, "vault_writer", None)):
        return _refusal(request, 404, "video_style_rule_unknown", f"There is no video style rule {rule_id!r}.")
    await _emit(request, "user_override", "video_style_rule_removed", "Removed a video style rule",
                {"rule": rule_id}, importance="medium")
    return {"removed": rule_id}


# ---- VID1-10: proof of improvement -----------------------------------------


class GoldenAddBody(BaseModel):
    project: str = Field(min_length=1, max_length=200)
    note: str = Field(default="", max_length=500)


class GoldenDecideBody(BaseModel):
    choice: str = Field(min_length=1, max_length=10)


def _golden_refusal(request: Request, exc: Any) -> JSONResponse:
    return _refusal(request, exc.status, exc.reason, exc.detail)


@router.get("/progress")
async def quality_trend(request: Request, limit: int = 50, offset: int = 0) -> dict[str, Any]:
    """The four numbers for every project, oldest first (the trend)."""
    from agntspace.video.quality_metrics import trend

    return await trend(_svc(request), limit=max(1, min(int(limit), 200)), offset=max(0, int(offset)))


@router.get("/projects/{pid}/progress")
async def quality_numbers(request: Request, pid: str) -> dict[str, Any]:
    """The four numbers for one project, each with how it was measured."""
    from agntspace.video.quality_metrics import project_numbers

    svc = _svc(request)
    await _project_or_404(svc, pid)
    return await project_numbers(svc, pid)


@router.get("/golden")
async def list_golden(request: Request) -> dict[str, Any]:
    from agntspace.video.quality_metrics import GoldenService

    return await GoldenService(_svc(request)).page()


@router.post("/golden")
async def add_golden(request: Request, body: GoldenAddBody):  # noqa: ANN201
    """Mark a project as a golden brief; its latest verified render is the baseline."""
    from agntspace.video.quality_metrics import GoldenError, GoldenService

    svc = _svc(request)
    try:
        out = await GoldenService(svc).add(body.project, body.note)
    except GoldenError as exc:
        return _golden_refusal(request, exc)
    await _emit(request, "user", "video_golden_added", "Added a video project to the golden set",
                {"project": body.project, "brief": out["id"], "baseline": out["baseline_render"]})
    return out


@router.delete("/golden/{bid}")
async def remove_golden(request: Request, bid: str):  # noqa: ANN201
    from agntspace.video.quality_metrics import GoldenService

    out = await GoldenService(_svc(request)).remove(bid)
    await _emit(request, "user", "video_golden_removed", "Removed a video project from the golden set", {"brief": bid},
                importance="low")
    return out


@router.post("/golden/{bid}/compare")
async def compare_golden(request: Request, bid: str):  # noqa: ANN201
    """A blind pair: the baseline and the newest verified render, in random order."""
    from agntspace.video.quality_metrics import GoldenError, GoldenService

    try:
        out = await GoldenService(_svc(request)).compare(bid)
    except GoldenError as exc:
        return _golden_refusal(request, exc)
    await _emit(request, "user", "video_golden_compared", "Started a blind comparison of a golden brief",
                {"brief": bid, "comparison": out["id"]}, importance="low")
    return out


@router.post("/golden/comparisons/{cid}/decide")
async def decide_golden(request: Request, cid: str, body: GoldenDecideBody):  # noqa: ANN201
    from agntspace.video.quality_metrics import GoldenError, GoldenService

    try:
        out = await GoldenService(_svc(request)).decide(cid, body.choice)
    except GoldenError as exc:
        return _golden_refusal(request, exc)
    await _emit(request, "user", "video_golden_decided", f"Picked {out['picked']} in a blind golden comparison",
                {"comparison": cid, "picked": out["picked"]})
    return out


# ---- VID1-09: style study ----------------------------------------------------


@router.post("/projects/{pid}/style-study")
async def request_style_study(request: Request, pid: str):  # noqa: ANN201
    """Queue a study of this video's style; the notes come back as a proposal."""
    from agntspace.video.edit_list import NoTranscript
    from agntspace.video.style_study import StyleStudyService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        job = await StyleStudyService(svc).request(pid)
    except NoTranscript as exc:
        return _edit_refusal(request, exc)
    await _emit(request, "user", "video_style_study_requested", f"Asked for a style study of {project['title']}",
                {"project": pid, "job": job["id"]})
    return JSONResponse({"job": annotate_job(job, _catalog(request))}, status_code=202)


@router.get("/projects/{pid}/style-study")
async def get_style_study(request: Request, pid: str) -> dict[str, Any]:
    from agntspace.video.style_study import StyleStudyService

    svc = _svc(request)
    await _project_or_404(svc, pid)
    job = await StyleStudyService(svc).latest(pid)
    return {"job": annotate_job(job, _catalog(request)) if job else None}


# ---- VID1-12: script stage ---------------------------------------------------


class ScriptBody(BaseModel):
    title: str = Field(default="", max_length=150)
    description: str = Field(default="", max_length=2000)
    outline: list[str] = Field(default_factory=list)
    beats: list[dict[str, Any]] = Field(default_factory=list)


class ScriptDraftBody(BaseModel):
    sources: list[str] = Field(default_factory=list)
    brief: str = Field(default="", max_length=2000)
    target_seconds: int = Field(default=120, ge=15, le=3600)


def _script_refusal(request: Request, exc: Any) -> JSONResponse:
    return _refusal(request, exc.status, exc.reason, exc.detail)


@router.get("/projects/{pid}/script")
async def get_script(request: Request, pid: str) -> dict[str, Any]:
    """The latest script, aligned to the transcript when one exists, with the
    title, description and chapters it gives."""
    from agntspace.video.script import ScriptService

    svc = _svc(request)
    await _project_or_404(svc, pid)
    service = ScriptService(svc)
    out = await service.view(pid)
    out["versions"] = len(await service.versions(pid))
    job = await svc.store.latest_job(pid, kind="script_draft")
    out["job"] = annotate_job(job, _catalog(request)) if job else None
    return out


@router.put("/projects/{pid}/script")
async def save_script(request: Request, pid: str, body: ScriptBody):  # noqa: ANN201
    """Save the person's version of the script (a correction of an agent draft)."""
    from agntspace.video.script import ScriptError, ScriptService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        out = await ScriptService(svc).save(pid, title=body.title, description=body.description, outline=body.outline,
                                            beats=body.beats, author="user")
    except ScriptError as exc:
        return _script_refusal(request, exc)
    await _emit(request, "user_override" if out["corrected"] else "user", "video_script_saved",
                f"Edited the script of {project['title']}", {"project": pid, "version": out["version"],
                                                              "corrected": out["corrected"]})
    return out


@router.post("/projects/{pid}/script-draft")
async def request_script_draft(request: Request, pid: str, body: ScriptDraftBody):  # noqa: ANN201
    """Ask the agent for a script from the person's notes."""
    from agntspace.video.script import ScriptError, ScriptService

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        job = await ScriptService(svc).request(pid, sources=body.sources, brief=body.brief,
                                               target_seconds=body.target_seconds)
    except ScriptError as exc:
        return _script_refusal(request, exc)
    await _emit(request, "user", "video_script_draft_requested", f"Asked for a script for {project['title']}",
                {"project": pid, "job": job["id"], "notes": len(body.sources)})
    return JSONResponse({"job": annotate_job(job, _catalog(request))}, status_code=202)


@router.post("/projects/{pid}/narrate")
async def request_narration(request: Request, pid: str):  # noqa: ANN201
    """VID1-13: make a video without a camera from the project's script."""
    from agntspace.video.narrate import NarrateService
    from agntspace.video.script import ScriptError

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    try:
        job = await NarrateService(svc).request(pid)
    except ScriptError as exc:
        return _script_refusal(request, exc)
    await _emit(request, "user", "video_narrate_requested", f"Asked for {project['title']} without a camera",
                {"project": pid, "job": job["id"]})
    return JSONResponse({"job": annotate_job(job, _catalog(request))}, status_code=202)


# ---- VID1-07: generated media ----------------------------------------------


class GenerateBody(BaseModel):
    provider: str = Field(min_length=1, max_length=100)
    prompt: str = Field(min_length=1, max_length=4000)
    kind: str = Field(default="image", max_length=20)


def _generation_service(request: Request, svc: Any) -> Any:
    from agntspace.video.generation import GenerationService

    return GenerationService(svc, credentials=getattr(request.app.state, "credential_store", None),
                             cost_tracker=getattr(request.app.state, "cost_tracker", None))


@router.get("/generation/providers")
async def generation_providers(request: Request) -> dict[str, Any]:
    """The configured providers, which can be used, and why not (no key, not supported)."""
    items = _generation_service(request, _svc(request)).providers()
    return {"items": items, "total": len(items), "has_more": False}  # arch:bounded-by-domain — the YAML's provider list


@router.post("/projects/{pid}/generate")
async def generate_media(request: Request, pid: str, body: GenerateBody):  # noqa: ANN201
    """Generate an image for this video with a provider the person set up. A
    confirm-tier action: 428 until the person confirms the provider and cost."""
    from agntspace.security.middleware import ActionDenied, ConfirmationRequired, enforce
    from agntspace.video.generation import GenerationError

    svc = _svc(request)
    project = await _project_or_404(svc, pid)
    contract = getattr(request.app.state, "contract", None)
    if contract is not None:
        confirmed = request.headers.get("x-contract-confirmed", "").strip().lower() == "true"
        try:
            enforce(contract, "generate_media", skip_confirmation=confirmed)
        except ActionDenied as exc:
            return _refusal(request, 403, "video_generate_blocked", str(exc.reason))
        except ConfirmationRequired as exc:
            return _refusal(request, 428, "video_generate_needs_confirmation", str(exc.reason))
    try:
        out = await _generation_service(request, svc).generate(pid, provider=body.provider, prompt=body.prompt,
                                                               kind=body.kind)
    except GenerationError as exc:
        return _refusal(request, exc.status, exc.reason, exc.detail)
    await _emit(request, "user", "video_media_generated", f"Generated an image for {project['title']}",
                {"project": pid, "asset": out["id"], "provider": body.provider,
                 "estimated_cost_usd": out["estimated_cost_usd"]}, importance="high")
    return out
