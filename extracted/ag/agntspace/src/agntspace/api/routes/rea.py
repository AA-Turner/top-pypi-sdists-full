"""Direct owner only. Polling does not start programs or make tool calls."""

import logging
import threading
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from agntspace.api.private_access import direct_owner
from agntspace.integrations import rea
from agntspace.mcp.contract_action import MCP_CONTRACT_ACTION, mcp_integration
from agntspace.security.middleware import ActionDenied, AgentFrozen, ConfirmationRequired, enforce

log = logging.getLogger(__name__)
_busy = threading.Lock()


def _owner(request: Request, response: Response) -> None:
    if not direct_owner(request):
        raise HTTPException(403, "local_only")
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/rea", tags=["rea"], dependencies=[Depends(_owner)])


@router.get("/summary")
def rea_summary(request: Request) -> dict:
    """Launcher metric only. No filesystem, network or process probes on the dashboard."""
    catalog = getattr(request.app.state, "rea_catalog", None) or {}
    return {
        "observed": catalog.get("observed"),
        "healthy": catalog.get("healthy"),
        "running": bool(getattr(request.app.state, "rea_running", None)),
    }


@router.get("/status")
def rea_status(request: Request) -> dict:
    snapshot = rea.status()
    catalog = getattr(request.app.state, "rea_catalog", None)
    if catalog and catalog["version"] == snapshot["version"]:
        snapshot["catalog"] = catalog
    snapshot["running"] = getattr(request.app.state, "rea_running", None)
    return snapshot


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Action(Command):
    action: Literal["check", "launch", "inspect", "folder"]


class OpenProject(Command):
    action: Literal["open"]
    file: str = Field(min_length=1, max_length=255, pattern=r"^[^/\\:\x00-\x1f]+$")


class ListUnits(Command):
    action: Literal["units"]
    index: int = Field(default=0, ge=0, le=2_147_483_547, strict=True)


class Decompile(Command):
    action: Literal["decompile"]
    unit: str = Field(min_length=1, max_length=2048, pattern=r"^[^-\s\x00-\x1f][^\x00-\x1f]*$")
    item: str = Field(min_length=1, max_length=512, pattern=r"^[^-\s\x00-\x1f][^\x00-\x1f]*$")
    kind: Literal["method", "type"] = "method"


def _authorize(request: Request, action: str) -> None:
    contract = getattr(request.app.state, "contract", None)
    if contract is None or getattr(request.app.state, "frozen", False):
        raise HTTPException(503, "unavailable")
    confirmed = request.headers.get("x-contract-confirmed") == "true"
    try:
        enforce(contract, "run_command", skip_confirmation=confirmed)
        if action in {"inspect", "open", "units", "decompile"}:
            for server in ("rea", "jeb"):
                enforce(
                    contract,
                    MCP_CONTRACT_ACTION,
                    integration=mcp_integration(server),
                    skip_confirmation=confirmed,
                )
    except AgentFrozen as exc:
        raise HTTPException(503, "unavailable") from exc
    except ActionDenied as exc:
        raise HTTPException(403, "blocked") from exc
    except ConfirmationRequired as exc:
        raise HTTPException(428, "confirm") from exc
    if not confirmed:
        raise HTTPException(428, "confirm")


def _dispatch(request: Request, body: Action | OpenProject | ListUnits | Decompile) -> dict:
    if isinstance(body, OpenProject):
        return rea.open_project(body.file)
    if isinstance(body, ListUnits):
        return rea.units(body.index)
    if isinstance(body, Decompile):
        return rea.decompile(body.unit, body.item, body.kind)
    if body.action == "folder":
        return rea.show_folder()
    if body.action == "launch":
        if rea.status()["listening"]:
            raise HTTPException(409, "listening")
        return rea.launch()
    if body.action == "inspect":
        return rea.inspect()
    request.app.state.rea_catalog = None
    result = rea.check()
    request.app.state.rea_catalog = {
        **result,
        "checked_at": datetime.now(UTC).isoformat(),
    }
    return result


@router.post("/action")
def rea_action(request: Request, body: Action | OpenProject | ListUnits | Decompile) -> dict:
    _authorize(request, body.action)
    if not _busy.acquire(blocking=False):
        raise HTTPException(409, "busy")
    try:
        request.app.state.rea_running = body.action
        result = _dispatch(request, body)
        activity = getattr(request.app.state, "activity_logger", None)
        if activity is not None:
            try:
                activity.log(
                    category="security",
                    action="rea_" + body.action,
                    summary="Local REA action approved",
                    details={"action": body.action},
                    importance="high",
                )
                request.state.activity_recorded = True
            except Exception:
                # The action already succeeded. Leave the generic middleware fallback enabled.
                log.exception("Could not record REA activity for %s", body.action)
        return result
    except rea.ReaError as exc:
        code = 409 if str(exc) in {"offline", "input_missing"} else 502
        raise HTTPException(code, str(exc)) from exc
    except (OSError, KeyError, ValueError, TypeError) as exc:
        log.warning("REA %s failed (%s)", body.action, type(exc).__name__)
        raise HTTPException(502, "invalid_reply") from exc
    finally:
        request.app.state.rea_running = None
        _busy.release()
