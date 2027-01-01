from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from fastapi import APIRouter, Request

from agent_server.app import AgentServerContext


router = APIRouter()


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat().replace("+00:00", "Z") if value is not None else None


@router.get("/v1/status")
async def status(request: Request) -> dict[str, Any]:
    context = AgentServerContext.get_context()
    server_status, context_record, session = await context.status_snapshot()
    session_runtime = context.unique_session if context.sessions else None
    context_payload = None
    session_payload = None
    if context_record is not None:
        context_payload = {
            "runtime_id": context_record.runtime_id,
            "harness_id": (
                session_runtime.harness.id
                if session_runtime is not None
                else context_record.harness_id
            ),
            "session_id": context_record.session_id,
        }
    if session is not None:
        assert session_runtime is not None  # Published Sessions retain their owning runtime.
        session_payload = {
            "session_id": session.session_id,
            "status": session_runtime.harness.status.value,
            "backend_session_id": session.backend_session_id,
            "activity": {
                "active_turn_id": session.active_turn_id,
                "inflight_model_requests": 0,
            },
        }
    return {
        "request_id": request.state.request_id,
        "status": server_status.value,
        "create": {
            "state": (
                "not_started"
                if session_runtime is None
                else "failed"
                if session_runtime.initialization_error is not None
                else "succeeded"
                if session_runtime.initialized_at is not None
                else "initializing"
            ),
            "started_at": _iso(
                session_runtime.created_at if session_runtime is not None else None
            ),
            "finished_at": _iso(
                session_runtime.initialized_at
                if session_runtime is not None
                else None
            ),
            "error": (
                {
                    "code": session_runtime.initialization_error.code,
                    "message": session_runtime.initialization_error.message,
                    "details": dict(session_runtime.initialization_error.details),
                }
                if session_runtime is not None
                and session_runtime.initialization_error is not None
                else None
            ),
        },
        "context": context_payload,
        "session": session_payload,
        "config": context.public_config(),
        "implemented_backends": context.harness_manager.implemented_ids(),
        "known_backends": context.harness_manager.ids(),
    }
