"""Connector discovery (ARMS plan, Phase 6).

``POST /api/connectors/discover {app, propose?}``: the ways the agent could
reach an app, lightest first (built in, CLI, API, MCP server), each with its
context cost. With ``propose`` the options are filed as an
``integration-gap`` proposal. The engine is
``integrations/connector_discovery.py``; the agent's ``discover_connector``
tool and ``agntspace connectors discover`` run the same code.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

router = APIRouter(prefix="/connectors", tags=["connectors"])


@router.get("/usage")
async def connector_usage(request: Request, days: int = 30) -> dict:
    """Token use per outside app over the last ``days``: tools, tokens per
    prompt, prompt tokens over the window, calls made, last call. Bounded by
    domain (the installed apps): never paginated."""
    from agntspace.integrations.app_usage import compute_app_usage

    return await compute_app_usage(request.app.state, days=max(1, min(days, 366)))


class DiscoverRequest(BaseModel):
    app: str
    propose: bool = False


@router.post("/discover")
async def discover_connector(request: Request, body: DiscoverRequest) -> dict:
    """Find the options for ``app``; file them as a proposal when ``propose``."""
    from agntspace.integrations.connector_discovery import run_discovery

    try:
        result = await run_discovery(request.app.state, body.app, propose_it=body.propose)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if body.propose:
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            try:
                activity.log(
                    category="agent",
                    action="connector_discovery_proposed",
                    summary=f"Looked for ways to connect {result['app']}: {result['total']} options",
                    details={"app": result["app"], "options": result["total"],
                             "proposal_id": result.get("proposal_id", "")},
                    importance="medium",
                )
                request.state.activity_recorded = True
            except Exception:
                pass
    return result
