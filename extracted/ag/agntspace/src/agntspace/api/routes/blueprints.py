"""Automation Blueprints API (Hermes borrow #5).

List blueprints + instantiate one as a real cron job. UI surface: the
Blueprints panel on the Heartbeat page (Rule 24); workflow test:
tests/e2e/workflows/test_blueprint_instantiate.py (Rule 19).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request

log = logging.getLogger(__name__)

router = APIRouter(prefix="/blueprints", tags=["blueprints"])


def _catalog(request: Request):
    catalog = getattr(request.app.state, "blueprints", None)
    if catalog is None:
        raise HTTPException(status_code=503, detail="Blueprint catalog not initialized")
    return catalog


@router.get("")
async def list_blueprints(request: Request) -> dict:
    """All valid blueprints with their param specs (Rule-20 shape)."""
    return _catalog(request).list_blueprints()


@router.post("/{name}/instantiate")
async def instantiate_blueprint(request: Request, name: str) -> dict:
    """Create a cron job from a blueprint (body: {values: {param: value}})."""
    from agntspace.automation.blueprints import BlueprintError

    catalog = _catalog(request)
    cron = getattr(request.app.state, "cron", None)
    if cron is None:
        raise HTTPException(status_code=503, detail="Cron scheduler not initialized")
    body = await request.json()
    values = body.get("values") if isinstance(body.get("values"), dict) else {}
    try:
        job = await catalog.instantiate(name, values, cron=cron)
    except BlueprintError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return {"ok": True, **job}
