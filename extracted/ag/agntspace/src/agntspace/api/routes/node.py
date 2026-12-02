"""This machine as a node for other devices (remote-node program N2,
2026-09-08). Human twins of the ``node_preflight`` tool — the same
``build_node_preflight`` the CLI reads — the one auto remedy the preflight
offers (listening on the network, written through the same path as
``agntspace init --allow-remote-bind``), and the vault move (half 2): the
node's side receives a staged import; the moving machine's side pairs,
inspects, exports, uploads and parks itself, with rollback.
"""

from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from agntspace.infra.node_preflight import build_node_preflight, enable_network_listening
from agntspace.infra.vault_move import ImportRefused, inspect_vault, stage_import

log = logging.getLogger(__name__)

router = APIRouter(prefix="/node", tags=["node"])


async def _emit(request: Request, action: str, summary: str, details: dict, importance: str = "medium") -> None:
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    # The classification row for this path must not log a second copy.
    request.state.activity_recorded = True
    try:
        activity.log("security", action, summary, details, importance=importance)
    except Exception:  # noqa: BLE001
        log.debug("%s event failed", action, exc_info=True)


def _paths(request: Request) -> tuple[Path, Path, Path]:
    settings = getattr(request.app.state, "settings", None)
    from agntspace.infra.config import app_home

    home = Path(getattr(settings, "app_dir", None) or app_home())
    root = Path(getattr(settings, "root_dir", None) or getattr(settings, "vault_dir", None) or "")
    config_path = getattr(settings, "config_path", None)
    if not config_path:
        raise HTTPException(status_code=503, detail="This process has no config.toml to write (setup mode?).")
    return root, home, Path(str(config_path))


@router.get("/preflight")
async def node_preflight(request: Request) -> dict[str, Any]:
    """Measured, never estimated: can this machine be the node other devices
    connect to, and what would change (N4: where private flows will run)."""
    return await build_node_preflight(request.app.state)


@router.post("/listen")
async def node_listen(request: Request) -> dict[str, Any]:
    """The preflight's `listen_on_network` remedy: from the next start the
    server binds every interface, and every other device must present a
    credential (a pairing code or a token). Written because the person asked
    from Settings — never inferred, and through the one writer the CLI uses."""
    settings = getattr(request.app.state, "settings", None)
    config_path = getattr(settings, "config_path", None)
    if not config_path:
        raise HTTPException(status_code=503, detail="This process has no config.toml to write (setup mode?).")
    try:
        result = await asyncio.to_thread(enable_network_listening, Path(str(config_path)))
    except Exception as exc:  # noqa: BLE001
        log.warning("enable_network_listening failed", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Could not write the setting: {exc}") from exc
    await _emit(
        request, "node_listen_enabled",
        "This AgntSpace will listen on the network from its next start — other devices can pair with it",
        {"host": result["host"], "config_path": str(config_path)}, importance="high",
    )
    return {
        "ok": True, **result,
        "note": "Restart AgntSpace for this to take effect (a service installed with agntspace install-daemon: reinstall it once so it picks up the address). From then on every other device must present a credential — pair it from Settings → Security → Remote access.",
    }


class RestartRequest(BaseModel):
    reason: str = Field("user", max_length=80, description="Why — recorded as the restart's intent")


@router.post("/restart")
async def node_restart(request: Request, body: RestartRequest) -> dict[str, Any]:
    """Restart AgntSpace under its supervisor (remote-node N2): every process
    of the stack restarts, a staged vault import is applied between boots,
    a new `[server] host` takes effect. The intent is declared BEFORE the
    exit (the supervisor otherwise reads it as an unexplained death)."""
    settings = getattr(request.app.state, "settings", None)
    reason = body.reason.strip() or "user"
    log_dir = getattr(settings, "log_dir", None)
    if log_dir:
        try:
            from agntspace.automation.supervisor_state import record_restart_intent

            record_restart_intent(Path(str(log_dir)), reason=reason, source="api:node/restart")
        except Exception:  # noqa: BLE001
            log.debug("restart intent not recorded", exc_info=True)
    await _emit(request, "server_restart_requested", f"AgntSpace restarts itself ({reason}); a staged vault import, if any, is applied between boots", {"reason": reason}, importance="high")
    from agntspace.infra.self_restart import restart_server

    asyncio.get_running_loop().call_later(0.8, restart_server, f"node:{reason}")
    return {"ok": True, "restart_in_seconds": 1, "note": "AgntSpace restarts now — every process of it. This page reconnects by itself; if this machine just started listening on the network, reach it by its new address."}


# ── the NODE's side of a move ──────────────────────────────────────────────

@router.get("/import/status")
async def node_import_status(request: Request) -> dict[str, Any]:
    """What this node's vault holds now — what a move would replace — plus
    whether an import is already staged for the next start."""
    root, _, config_path = _paths(request)
    vault = await asyncio.to_thread(inspect_vault, root)
    pending = ""
    try:
        import tomllib

        with open(config_path, "rb") as fh:
            pending = str((tomllib.load(fh).get("server") or {}).get("pending_import") or "")
    except Exception:  # noqa: BLE001
        pending = ""
    from agntspace.api.routes.health import _get_version

    return {"vault": vault, "pending_import": pending, "version": _get_version(), "accepts_format": 1}


@router.post("/import")  # ui-exempt:external-client — called by the MOVING machine's server on behalf of its own Settings → Security → Node → Move (ui/src/pages/settings/NodeSection.tsx); no human calls it on the receiving node
async def node_import(request: Request, replace: bool = False) -> dict[str, Any]:
    """Receive a move archive (the request body, streamed to disk) and STAGE
    it beside the current vault; the swap happens at the next start, before
    any database opens. Refuses a vault that holds a person's data unless
    ``replace`` is given. The master key the credentials were sealed under
    rides in ``X-Agntspace-Master-Key`` (this connection is TLS-verified by
    the mover; the archive never contains its own key)."""
    root, home, config_path = _paths(request)
    master_key = str(request.headers.get("x-agntspace-master-key") or "").strip()
    if not master_key:
        raise HTTPException(status_code=400, detail="The move must carry the master key its credentials were sealed under (X-Agntspace-Master-Key).")
    incoming_dir = home / "tmp"
    incoming_dir.mkdir(parents=True, exist_ok=True)
    archive = incoming_dir / "incoming-move.tar.gz"
    received = 0
    try:
        with open(archive, "wb") as fh:
            async for chunk in request.stream():
                fh.write(chunk)
                received += len(chunk)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=400, detail=f"The upload did not complete: {exc}") from exc
    try:
        result = await asyncio.to_thread(stage_import, archive, root_dir=root, app_home=home, config_path=config_path, master_key=master_key, replace=replace)
    except ImportRefused as exc:
        await _emit(request, "vault_import_refused", "A vault move was refused: this node's vault holds a person's data and replace was not given", {"previous": exc.status}, importance="medium")
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from None
    finally:
        try:
            archive.unlink()
        except OSError:
            pass
    await _emit(
        request, "vault_import_staged",
        f"A vault from {result['manifest'].get('source_host') or 'another machine'} was staged on this node; it becomes the vault at the next start",
        {"staged": result["staged"], "files": result["files"], "bytes": received, "replaced": result["replaced"]}, importance="high",
    )
    return {"ok": True, "bytes": received, **result, "note": "Restart AgntSpace on this node: the staged vault becomes its vault, the previous one is kept aside, and the moved credentials are unlocked with the master key it now holds."}


# ── the MOVING machine's side ───────────────────────────────────────────────

class MoveInspectRequest(BaseModel):
    link_or_code: str = Field(..., description="The node's pairing link (from its Pair a device screen) or the bare code")
    node: str = Field("", description="The node's address, for a bare code")
    fingerprint: str = Field("", description="The node CA's fingerprint (or a prefix), for a bare code over https")
    label: str = Field("", description="What the node should call this machine")


class MoveStartRequest(BaseModel):
    replace: bool = Field(False, description="Replace the node's vault even though it holds a person's data (it is kept aside there, not deleted)")


def _move(request: Request):
    move = getattr(request.app.state, "vault_move", None)
    if move is None:
        raise HTTPException(status_code=503, detail="Moving is not available in this process.")
    return move


@router.post("/move/inspect")
async def node_move_inspect(request: Request, body: MoveInspectRequest) -> dict[str, Any]:
    """Step 1: pair with the node (CA checked against the link's fingerprint
    before the code is sent) and read what its vault holds — so the person
    sees what a move would replace before anything is copied."""
    move = _move(request)
    from agntspace.security.pairing_client import PairRefused

    try:
        status = await move.inspect(body.link_or_code, node=body.node or None, fingerprint=body.fingerprint or None, label=body.label)
    except PairRefused as exc:
        raise HTTPException(status_code=400, detail={"code": exc.code, "message": str(exc), **exc.detail}) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    await _emit(request, "vault_move_inspected", f"Paired with {status['node'].get('url')} to move the vault there; its vault was inspected", {"node": status["node"].get("url"), "remote": status.get("remote")}, importance="medium")
    return status


@router.post("/move")
async def node_move_start(request: Request, body: MoveStartRequest) -> dict[str, Any]:
    """Step 2: export this vault (consistent database snapshots, credentials
    re-keyed under a fresh master key, the curated config), upload it to the
    paired node, and park this AgntSpace. Progress: GET /api/node/move/status."""
    move = _move(request)
    try:
        status = await move.start(replace=body.replace)
    except ImportRefused as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from None
    await _emit(request, "vault_move_started", f"Moving the vault to {status['node'].get('url')} (replace={body.replace})", {"node": status["node"].get("url"), "replace": body.replace}, importance="high")
    return status


@router.get("/move/status")
async def node_move_status(request: Request) -> dict[str, Any]:
    return _move(request).status()


@router.post("/move/rollback")
async def node_move_rollback(request: Request) -> dict[str, Any]:
    """Un-park this AgntSpace: it owns its vault again at the next start.
    The node's copy is not touched from here — the person stops the node."""
    move = _move(request)
    result = await move.rollback()
    await _emit(request, "vault_move_rolled_back", "The vault move was rolled back: this AgntSpace owns its vault again at the next start", {"was": result.get("moved_to", "")}, importance="high")
    return result
