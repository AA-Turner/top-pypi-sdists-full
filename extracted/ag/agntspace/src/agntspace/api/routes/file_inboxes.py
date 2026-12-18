"""Local inspection and owner policy changes. Only the scheduler moves files."""

from __future__ import annotations

import json
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Request, Response

from agntspace.automation.inbox_safety import GuardUnavailable
from agntspace.automation.inbox_setup import ManagedInboxes, StalePolicy
from agntspace.infra.sync_offload import run_sync_service

router = APIRouter(prefix="/file-inboxes", tags=["file-inboxes"])


def _local(request: Request, response: Response) -> None:
    # AccessGate attaches the principal to this request's ASGI scope.
    principal = request.scope.get("state", {}).get("access_principal")
    origins = request.headers.getlist("origin")
    if (
        getattr(principal, "via", None) != "loopback"
        or getattr(principal, "scope", None) != "full"
        or request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none")
        or request.url.hostname not in ("localhost", "127.0.0.1", "::1")
        or (origins and origins != [str(request.url.replace(path="", query=""))])
        or len(request.headers.getlist("host")) != 1
        or any(
            h in request.headers
            for h in ("forwarded", "x-forwarded-for", "x-forwarded-host", "x-real-ip")
        )
    ):
        raise HTTPException(403, "Open File inboxes on the primary computer.")
    response.headers["Cache-Control"] = "private, no-store"


@router.get("")
async def file_inbox_preview(
    request: Request,
    response: Response,
    channel: Literal["all", "personal", "archer", "library", "downloads"] = "personal",
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=50),
    view: Literal["all", "matched", "review"] = "all",
) -> dict:
    _local(request, response)
    watcher = getattr(request.app.state, "file_inboxes", None)
    if watcher is None:
        return {"mode": "off", "channels": []}
    return await run_sync_service(watcher.preview, channel, offset, limit, view)


def _managed(request: Request, response: Response) -> ManagedInboxes:
    _local(request, response)
    watcher = getattr(request.app.state, "file_inboxes", None)
    if not isinstance(watcher, ManagedInboxes):
        raise HTTPException(403, "Use the operator's local policy file.")
    return watcher


@router.get("/setup")
async def file_inbox_setup(request: Request, response: Response) -> dict:
    service = _managed(request, response)
    try:
        return await run_sync_service(service.setup)
    except (OSError, KeyError, ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(409, "Check local accounts and inbox policy.") from exc


@router.put("/setup")
async def update_file_inbox_setup(request: Request, response: Response) -> dict:
    service = _managed(request, response)
    if (
        request.headers.get("x-agntspace-inboxes") != "local"
        or request.headers.get("content-type", "").split(";")[0] != "application/json"
    ):
        raise HTTPException(403, "Use the local file inbox controls.")
    try:
        payload = await request.body()
        if len(payload) > 65536:
            raise HTTPException(413, "Reduce the number of rules.")
        data = json.loads(payload)
        if not isinstance(data, dict):
            raise TypeError("invalid request")
        result = await run_sync_service(service.save, data)
        request.state.activity_recorded = True
        return result
    except GuardUnavailable as exc:
        raise HTTPException(
            409, "Check the local account, reference settings and filing receipts."
        ) from exc
    except StalePolicy as exc:
        raise HTTPException(409, "Reload the current preview first.") from exc
    except (OSError, KeyError, ValueError, TypeError, AttributeError, RecursionError) as exc:
        raise HTTPException(400, "Check the rules and existing local folders.") from exc
