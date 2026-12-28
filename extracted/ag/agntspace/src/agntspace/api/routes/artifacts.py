"""Cross-project output inbox and isolated HTML printing."""

import asyncio

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from agntspace import artifacts
from agntspace.infra.i18n import t

router = APIRouter(prefix="/artifacts", tags=["artifacts"])


class SaveHtmlBody(BaseModel):
    project: str = Field(min_length=1, max_length=128)
    title: str = Field(min_length=1, max_length=240)
    content: str = Field(min_length=1, max_length=artifacts.MAX_HTML_BYTES)


class ExportPdfBody(BaseModel):
    project: str = Field(min_length=1, max_length=128)
    filename: str = Field(min_length=1, max_length=255)


@router.get("")
async def list_artifacts(request: Request, q: str = "", project: str = "", kind: str = "",
                         offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200)) -> dict:
    return await asyncio.to_thread(artifacts.list_artifacts, request.app.state.project_service,
                                   q=q, project=project, kind=kind, offset=offset, limit=limit)


@router.post("")
async def save_html(request: Request, body: SaveHtmlBody) -> dict:
    try:
        return await artifacts.save_html(request.app.state.project_service, request.app.state.vault_writer,
                                         **body.model_dump())
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(400, str(exc)) from exc


@router.post("/pdf")
async def export_pdf(request: Request, body: ExportPdfBody) -> dict:
    try:
        return await artifacts.export_pdf(request.app.state.project_service, request.app.state.vault_writer,
                                          **body.model_dump())
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(400, str(exc)) from exc
    except (ImportError, RuntimeError, TimeoutError) as exc:
        raise HTTPException(503, t("artifacts.renderFailed")) from exc


@router.get("/file")
async def download(request: Request, project: str, filename: str) -> FileResponse:
    try:
        path = artifacts.output_path(request.app.state.project_service, project, filename)
        if not path.is_file():
            raise FileNotFoundError("Artifact not found")
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(404, t("artifacts.missing")) from exc
    from agntspace.api.private_access import require_visible_file
    require_visible_file(request, path)
    # Never serve untrusted HTML as a same-origin executable document.
    return FileResponse(path, filename=filename, media_type="application/octet-stream",
                        headers={"X-Content-Type-Options": "nosniff"})
