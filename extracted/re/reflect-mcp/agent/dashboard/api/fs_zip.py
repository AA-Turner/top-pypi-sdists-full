# @scry.entry
# id: code.dashboard-api-fs-zip~048139da
# kind: code
# status: active
# weight: 0.55
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:zip", "zip",
#        "topic:downloads", "downloads"]
# summary: >
#   The routes of the folder zip download: POST /api/v1/fs/zip starts or
#   reuses a folder's build, GET /api/v1/fs/zip?path= answers its state,
#   GET /api/v1/fs/zips lists all jobs for the app-wide toast, POST
#   .../{job}/cancel and .../{job}/seen, DELETE .../{job} removes a kept zip,
#   and GET .../{job}/file serves it with Range support until it expires.
#   Also: fs zip api, download zip route, zip status.
# rationale: >
#   The zip lives outside the project root, so /api/v1/fs/stream cannot
#   serve it; this route has the same login and Range behaviour.
# applies: >
#   changing the folder zip API, debugging a 404 on a zip download
# seeded_questions:
#   - "Which route downloads a folder zip?"
#   - "api v1 fs zip"
# depends_on: ["design.folder-zip-download~958d20c9"]
# @scry.entry.end
"""/api/v1/fs/zip: build, follow and download the zip of a folder."""
from __future__ import annotations

import time
from typing import Literal

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError
from agent.dashboard.core import folder_zip_jobs as jobs
from agent.dashboard.core import fs as core
from agent.dashboard.core.paths import PATHS


class ZipLeftOut(BaseModel):
    path: str
    reason: str


class ZipKept(BaseModel):
    """A finished zip that can be downloaded."""
    build: int
    size: int
    sha256: str
    files: int
    left_out_count: int
    left_out: list[ZipLeftOut]
    built_at: float
    expires_at: float
    download_url: str


class ZipJob(BaseModel):
    """The latest build of a folder's zip, and the zip kept from the last
    build that finished. Times are seconds since 1970."""
    id: str
    path: str
    name: str
    state: Literal["queued", "counting", "building", "done", "failed", "cancelled"]
    build: int
    error: str | None
    files_total: int
    bytes_total: int
    bytes_done: int
    finished_at: float | None
    seen: bool
    #: The build was refused for disk space.
    no_space: bool
    kept: ZipKept | None


class ZipState(BaseModel):
    job: ZipJob | None


class ZipList(BaseModel):
    now: float
    jobs: list[ZipJob]


class ZipRequest(BaseModel):
    path: str


class ZipSeen(BaseModel):
    build: int


class ZipOk(BaseModel):
    ok: bool


def _job(rec: dict) -> ZipJob:
    kept = rec.get("kept")
    if kept:
        kept = ZipKept(**{k: kept[k] for k in ZipKept.model_fields if k != "download_url"},
                       download_url=f"/api/v1/fs/zip/{rec['id']}/file?v={kept['build']}")
    return ZipJob(kept=kept, no_space=rec.get("need_bytes") is not None,
                  **{k: rec.get(k) for k in ZipJob.model_fields if k not in ("kept", "no_space")})


def _folder(path: str) -> tuple[str, str]:
    """(root-relative path, name for the zip) of a folder the page may show."""
    found = core.resolve(PATHS.root, path)
    if found is None or not found[0].is_dir():
        raise ApiError(404, "not_found", "No such folder.")
    p, rel = found
    return rel, (p.name if rel else PATHS.root.resolve().name) or "root"


def build_router(require_user) -> APIRouter:
    router = APIRouter()
    missing = {404: {"description": "No such folder or zip"}}

    @router.get("/fs/zip", response_model=ZipState, operation_id="get_fs_zip", responses=missing)
    def get_fs_zip(path: str = "", _email: str = Depends(require_user)):
        rel, _name = _folder(path)
        rec = jobs.get(PATHS.root, jobs.job_id(rel))
        return ZipState(job=_job(rec) if rec else None)

    @router.get("/fs/zips", response_model=ZipList, operation_id="list_fs_zips")
    def list_fs_zips(_email: str = Depends(require_user)):
        return ZipList(now=time.time(), jobs=[_job(r) for r in jobs.all_jobs(PATHS.root)])

    @router.post("/fs/zip", response_model=ZipJob, operation_id="start_fs_zip", responses=missing)
    def start_fs_zip(body: ZipRequest, _email: str = Depends(require_user)):
        rel, name = _folder(body.path)
        return _job(jobs.request(PATHS.root, rel, name))

    @router.post("/fs/zip/{job}/cancel", response_model=ZipJob, operation_id="cancel_fs_zip",
                 responses=missing)
    def cancel_fs_zip(job: str, _email: str = Depends(require_user)):
        rec = jobs.cancel(PATHS.root, job)
        if rec is None:
            raise ApiError(404, "not_found", "No such zip.")
        return _job(rec)

    @router.post("/fs/zip/{job}/seen", response_model=ZipOk, operation_id="see_fs_zip")
    def see_fs_zip(job: str, body: ZipSeen, _email: str = Depends(require_user)):
        jobs.mark_seen(PATHS.root, job, body.build)
        return ZipOk(ok=True)

    @router.delete("/fs/zip/{job}", response_model=ZipOk, operation_id="delete_fs_zip",
                   responses=missing)
    def delete_fs_zip(job: str, _email: str = Depends(require_user)):
        if not jobs.delete_zip(PATHS.root, job):
            raise ApiError(404, "not_found", "No such zip.")
        return ZipOk(ok=True)

    @router.get("/fs/zip/{job}/file", operation_id="get_fs_zip_file", response_class=FileResponse,
                responses={200: {"description": "The zip",
                                 "content": {"application/zip": {"schema": {"type": "string",
                                                                            "format": "binary"}}}},
                           206: {"description": "The byte range a Range header asked for"},
                           404: {"description": "No such zip, or it has expired"}})
    def get_fs_zip_file(job: str, v: int = 0, _email: str = Depends(require_user)):
        rec = jobs.get(PATHS.root, job)
        kept = rec.get("kept") if rec else None
        # v pins the build: a chunked download never mixes two zips.
        if not kept or (v and v != kept["build"]):
            raise ApiError(404, "not_found", "This zip is no longer here. Build it again.")
        return FileResponse(jobs.zips_dir(PATHS.root) / kept["file"], media_type="application/zip",
                            filename=f"{rec['name']}.zip", content_disposition_type="attachment",
                            headers=dict(core.STREAM_HEADERS))

    return router
