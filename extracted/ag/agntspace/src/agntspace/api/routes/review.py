"""Media review desk: real generation outputs, durable pins, and skill notes."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from agntspace import artifacts

router = APIRouter(prefix="/review", tags=["review"])

_IMAGE_TYPES = {"png", "jpg", "jpeg", "webp", "gif"}  # arch:deterministic — browser-safe raster allowlist
_IMAGE_MEDIA = {  # arch:deterministic — fixed MIME mapping for the allowlisted raster suffixes
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "gif": "image/gif",
}


async def _db(request: Request):  # noqa: ANN202
    db = getattr(request.app.state, "db", None)
    if db is None:
        raise HTTPException(503, detail="Review storage is unavailable")
    if not getattr(request.app.state, "review_schema_ready", False):
        await db.execute(
            """CREATE TABLE IF NOT EXISTS media_review_comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_id TEXT NOT NULL,
                body TEXT NOT NULL,
                time_seconds REAL,
                x_ratio REAL,
                y_ratio REAL,
                producing_skill TEXT NOT NULL DEFAULT '',
                taught_note_id INTEGER,
                resolved INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )"""
        )
        await db.execute("CREATE INDEX IF NOT EXISTS idx_media_review_asset ON media_review_comments(asset_id, id)")
        await db.commit()
        request.app.state.review_schema_ready = True
    return db


def _row(row) -> dict:  # noqa: ANN001
    keys = ("id", "asset_id", "body", "time_seconds", "x_ratio", "y_ratio", "producing_skill", "taught_note_id", "resolved", "created_at")
    item = dict(zip(keys, row, strict=True))
    item["resolved"] = bool(item["resolved"])
    return item


async def _producer_for_asset(request: Request, asset_id: str) -> str:
    """Resolve attribution from server-owned records, never from the client."""
    if asset_id.startswith("video:"):
        from agntspace.video import jobs as video_jobs

        job = await video_jobs.get_registry().get(asset_id.removeprefix("video:"))
        return "video-producer" if job is not None and job.state == "completed" and job.path else ""
    if asset_id.startswith("image:"):
        try:
            project, filename = asset_id.removeprefix("image:").split(":", 1)
            rows = await asyncio.to_thread(
                artifacts.list_artifacts, request.app.state.project_service, project=project, limit=200
            )
        except (AttributeError, ValueError):
            return ""
        for item in rows["items"]:
            if item.get("filename") == filename and str(item.get("type", "")).lower() in _IMAGE_TYPES:
                return str(item.get("agent") or "")
    return ""


@router.get("/assets")
async def list_review_assets(request: Request, limit: int = Query(100, ge=1, le=200)) -> dict:
    """Combine real video jobs with image output artifacts; never synthesize jobs."""
    from agntspace.video import jobs as video_jobs

    videos = await video_jobs.get_registry().list(limit=limit)
    items = [{
        "id": f"video:{job.job_id}", "kind": "video", "source": "generation_job",
        "title": job.target or job.job_id, "created_at": job.finished_at or job.started_at,
        "status": job.state, "duration_seconds": job.duration_actual,
        "producing_skill": "video-producer", "preview_url": f"/api/video/jobs/{job.job_id}/file",
        "job_id": job.job_id,
    } for job in videos if job.state == "completed" and job.path]
    artifact_rows = await asyncio.to_thread(
        artifacts.list_artifacts, request.app.state.project_service, limit=limit, kind=""
    )
    for item in artifact_rows["items"]:
        kind = str(item.get("type", "")).lower()
        if kind not in _IMAGE_TYPES:
            continue
        project = str(item["project"])
        filename = str(item["filename"])
        items.append({
            "id": f"image:{project}:{filename}", "kind": "image", "source": "output_artifact",
            "title": item.get("title") or filename, "created_at": item.get("modified", ""),
            "status": "completed", "duration_seconds": None,
            "producing_skill": item.get("agent") or "",
            "preview_url": f"/api/review/image/{project}/{filename}",
            "project": project, "filename": filename,
        })
    items.sort(key=lambda item: item.get("created_at", ""), reverse=True)
    return {"items": items[:limit], "total": len(items)}


@router.get("/image/{project}/{filename}")
async def preview_image(request: Request, project: str, filename: str) -> FileResponse:
    try:
        path = artifacts.output_path(request.app.state.project_service, project, filename)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(404, detail="Image not found") from exc
    from agntspace.api.private_access import require_visible_file
    require_visible_file(request, path)
    kind = path.suffix.lower().lstrip(".")
    if kind not in _IMAGE_TYPES or not path.is_file():
        raise HTTPException(404, detail="Image not found")
    return FileResponse(path, media_type=_IMAGE_MEDIA[kind], headers={"X-Content-Type-Options": "nosniff"})


@router.get("/comments")
async def list_comments(request: Request, asset_id: str = Query(min_length=1, max_length=512)) -> dict:
    db = await _db(request)
    cursor = await db.execute(
        "SELECT id, asset_id, body, time_seconds, x_ratio, y_ratio, producing_skill, taught_note_id, resolved, created_at "
        "FROM media_review_comments WHERE asset_id = ? ORDER BY time_seconds, id", (asset_id,),
    )
    return {"items": [_row(row) for row in await cursor.fetchall()]}


class CommentBody(BaseModel):
    asset_id: str = Field(min_length=1, max_length=512)
    body: str = Field(min_length=1, max_length=2000)
    time_seconds: float | None = Field(default=None, ge=0, le=86400)
    x_ratio: float | None = Field(default=None, ge=0, le=1)
    y_ratio: float | None = Field(default=None, ge=0, le=1)
    producing_skill: str = Field(default="", max_length=128)


@router.post("/comments")
async def add_comment(request: Request, body: CommentBody) -> dict:
    if (body.x_ratio is None) != (body.y_ratio is None):
        raise HTTPException(400, detail="Image pins require both x and y")
    db = await _db(request)
    now = datetime.now(UTC).isoformat()
    producing_skill = await _producer_for_asset(request, body.asset_id)
    cursor = await db.execute(
        "INSERT INTO media_review_comments (asset_id, body, time_seconds, x_ratio, y_ratio, producing_skill, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (body.asset_id, body.body.strip(), body.time_seconds, body.x_ratio, body.y_ratio, producing_skill, now),
    )
    await db.commit()
    return {"id": cursor.lastrowid, **body.model_dump(exclude={"producing_skill"}), "producing_skill": producing_skill,
            "taught_note_id": None, "resolved": False, "created_at": now}


@router.post("/comments/{comment_id}/teach")
async def teach_skill(request: Request, comment_id: int) -> dict:
    db = await _db(request)
    cursor = await db.execute(
        "SELECT id, asset_id, body, time_seconds, x_ratio, y_ratio, producing_skill, taught_note_id, resolved, created_at "
        "FROM media_review_comments WHERE id = ?", (comment_id,),
    )
    row = await cursor.fetchone()
    if row is None:
        raise HTTPException(404, detail="Review comment not found")
    comment = _row(row)
    skill = await _producer_for_asset(request, comment["asset_id"])
    if not skill or request.app.state.skills.get_skill(skill) is None:
        raise HTTPException(409, detail="This output has no verified producing skill")
    if comment["taught_note_id"] is not None:
        return {"ok": True, "note_id": comment["taught_note_id"], "already_taught": True}
    location = f"at {comment['time_seconds']:.2f}s" if comment["time_seconds"] is not None else (
        f"at image pin {comment['x_ratio']:.3f}, {comment['y_ratio']:.3f}" if comment["x_ratio"] is not None else "on the output"
    )
    note_text = f"Media review for {comment['asset_id']} {location}: {comment['body']}"
    store = getattr(request.app.state, "skill_notes", None)
    if store is None:
        raise HTTPException(503, detail="Skill note storage is unavailable")
    note = await store.add(skill, note_text, source="user")
    await db.execute("UPDATE media_review_comments SET taught_note_id = ? WHERE id = ?", (note["id"], comment_id))
    await db.commit()
    return {"ok": True, "note_id": note["id"], "skill": skill, "already_taught": False}


@router.delete("/comments/{comment_id}")
async def delete_comment(request: Request, comment_id: int) -> dict:
    db = await _db(request)
    cursor = await db.execute("DELETE FROM media_review_comments WHERE id = ?", (comment_id,))
    await db.commit()
    if cursor.rowcount == 0:
        raise HTTPException(404, detail="Review comment not found")
    return {"ok": True, "id": comment_id}
