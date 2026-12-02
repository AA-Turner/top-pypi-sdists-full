"""Collections API — Phase 1: user-defined databases with typed properties.

Surfaces ``CollectionsService`` over HTTP. The UI's CollectionsPage +
CollectionDetailPage drive every call; the typed property editor renders
from each collection's schema.

Error contract (mirrors the service):
    KeyError        → 404 (unknown collection / item / non-canonical slug)
    ValueError      → 400 (validation failure — bad property def, bad value)
    FileExistsError → 409 (collection slug collision)

Rule 13: every mutating route is classified in
[api/activity_middleware.py](../activity_middleware.py) — collection-level
CRUD via prefix rows, item-level CRUD via suffix overrides (the item paths
share the ``/api/collections`` prefix, so overrides run first).

Rule 19: the full lifecycle is locked by
``tests/e2e/workflows/test_collections_lifecycle.py`` from day one.

Rule 20: every list response carries ``{items, total, has_more}`` where
``total`` is the true pre-pagination count.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Request
from pydantic import BaseModel, Field

from agntspace.infra.sync_offload import run_sync_service

log = logging.getLogger(__name__)

router = APIRouter(prefix="/collections", tags=["collections"])


def _service(request: Request):
    svc = getattr(request.app.state, "collections", None)
    if svc is None:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "collections_service_not_wired",
                "message": (
                    "CollectionsService is not attached to the running app. "
                    "This is a server-config issue, not a user error."
                ),
            },
        )
    return svc


def _http_error(exc: Exception) -> HTTPException:
    """Map the service's error contract to HTTP statuses."""
    if isinstance(exc, KeyError):
        # KeyError messages are wrapped in quotes by str() — unwrap.
        msg = exc.args[0] if exc.args else str(exc)
        return HTTPException(status_code=404, detail={"error": "not_found", "message": str(msg)})
    if isinstance(exc, FileExistsError):
        return HTTPException(status_code=409, detail={"error": "slug_conflict", "message": str(exc)})
    if isinstance(exc, ValueError):
        return HTTPException(status_code=400, detail={"error": "validation_failed", "message": str(exc)})
    log.exception("Unexpected collections error")
    return HTTPException(status_code=500, detail={"error": "internal", "message": str(exc)})


# ────────────────────────────────────────────────────────────────────
# Request models
# ────────────────────────────────────────────────────────────────────
class CollectionCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, description="User-facing collection name.")
    description: str = ""
    properties: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Typed property defs: [{key?, name, type, options?}].",
    )


class CollectionUpdateRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    properties: list[dict[str, Any]] | None = Field(
        default=None,
        description="When provided, REPLACES the property schema wholesale.",
    )


class ItemCreateRequest(BaseModel):
    title: str = Field(..., min_length=1)
    values: dict[str, Any] = Field(default_factory=dict)
    body: str = ""


class ItemUpdateRequest(BaseModel):
    title: str | None = None
    values: dict[str, Any] | None = Field(
        default=None,
        description="Per-key merge — only provided keys are validated + overwritten.",
    )
    body: str | None = None


# ────────────────────────────────────────────────────────────────────
# Collection CRUD
# ────────────────────────────────────────────────────────────────────
@router.get("")
async def list_collections(request: Request) -> dict[str, Any]:
    svc = _service(request)
    return svc.list_collections()


@router.post("")
async def create_collection(payload: CollectionCreateRequest, request: Request) -> dict[str, Any]:
    svc = _service(request)
    try:
        return await run_sync_service(svc.create_collection, 
            payload.name,
            description=payload.description,
            properties=payload.properties,
        )
    except (KeyError, ValueError, FileExistsError) as exc:
        raise _http_error(exc) from exc


@router.get("/{slug}")
async def get_collection(slug: str, request: Request) -> dict[str, Any]:
    svc = _service(request)
    try:
        return svc.get_collection(slug)
    except (KeyError, ValueError) as exc:
        raise _http_error(exc) from exc


@router.patch("/{slug}")
async def update_collection(slug: str, payload: CollectionUpdateRequest, request: Request) -> dict[str, Any]:
    svc = _service(request)
    try:
        return await run_sync_service(svc.update_collection, 
            slug,
            name=payload.name,
            description=payload.description,
            properties=payload.properties,
        )
    except (KeyError, ValueError) as exc:
        raise _http_error(exc) from exc


@router.delete("/{slug}")
async def delete_collection(slug: str, request: Request) -> dict[str, Any]:
    """Idempotent — a missing collection returns ``deleted: False`` (200)."""
    svc = _service(request)
    try:
        return await run_sync_service(svc.delete_collection, slug)
    except (KeyError, ValueError) as exc:
        raise _http_error(exc) from exc


# ────────────────────────────────────────────────────────────────────
# Item CRUD
# ────────────────────────────────────────────────────────────────────
@router.get("/{slug}/items")
async def list_items(
    slug: str,
    request: Request,
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
) -> dict[str, Any]:
    svc = _service(request)
    try:
        return svc.list_items(slug, limit=limit, offset=offset)
    except (KeyError, ValueError) as exc:
        raise _http_error(exc) from exc


@router.post("/{slug}/items")
async def create_item(slug: str, payload: ItemCreateRequest, request: Request) -> dict[str, Any]:
    svc = _service(request)
    try:
        return await run_sync_service(svc.create_item, 
            slug,
            title=payload.title,
            values=payload.values,
            body=payload.body,
        )
    except (KeyError, ValueError) as exc:
        raise _http_error(exc) from exc


@router.get("/{slug}/items/{item_slug}")
async def get_item(slug: str, item_slug: str, request: Request) -> dict[str, Any]:
    svc = _service(request)
    try:
        return svc.get_item(slug, item_slug)
    except (KeyError, ValueError) as exc:
        raise _http_error(exc) from exc


@router.patch("/{slug}/items/{item_slug}")
async def update_item(
    slug: str, item_slug: str, payload: ItemUpdateRequest, request: Request,
) -> dict[str, Any]:
    svc = _service(request)
    try:
        return await run_sync_service(svc.update_item, 
            slug,
            item_slug,
            title=payload.title,
            values=payload.values,
            body=payload.body,
        )
    except (KeyError, ValueError) as exc:
        raise _http_error(exc) from exc


@router.delete("/{slug}/items/{item_slug}")
async def delete_item(slug: str, item_slug: str, request: Request) -> dict[str, Any]:
    """Idempotent — a missing item returns ``deleted: False`` (200)."""
    svc = _service(request)
    try:
        return await run_sync_service(svc.delete_item, slug, item_slug)
    except (KeyError, ValueError) as exc:
        raise _http_error(exc) from exc
