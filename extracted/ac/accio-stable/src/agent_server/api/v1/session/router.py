from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from model_proxy.diagnostics import secret_values

from agent_server.app import AgentServerContext
from agent_server.api.v1.session.schemas import (
    AbortSessionRequest,
    AbortSessionResponse,
    CreateSessionRequest,
    CreateSessionResponse,
    GetSessionRequest,
    GetSessionResponse,
)
from agent_server.services.session import (
    abort_session as abort_session_service,
    create_session as create_session_service,
    get_session as get_session_service,
)
from agent_server.types.errors import ApiError


router = APIRouter(prefix="/session", tags=["session"])


async def require_supported_harness(request: Request) -> None:
    """Reject unsupported Harness IDs before validating Harness-specific fields."""
    body = await request.json()
    request.state.diagnostic_secrets = secret_values(body, request.headers, request.query_params)
    if isinstance(body, dict):
        harness_id = body.get("harness_id")
        manager = AgentServerContext.get_context().harness_manager
        if isinstance(harness_id, str) and not manager.is_implemented(harness_id):
            raise ApiError(
                501,
                "not_implemented",
                "Harness is not implemented.",
                {"harness_id": harness_id},
            )


@router.post(
    "/create",
    response_model=CreateSessionResponse,
    dependencies=[Depends(require_supported_harness)],
)
async def create_session(
    request: Request, payload: CreateSessionRequest
) -> CreateSessionResponse:
    context = AgentServerContext.get_context()
    if not context.harness_manager.contains(payload.harness_id):
        raise ApiError(
            400,
            "request_error",
            "Unknown harness_id.",
            {"harness_id": payload.harness_id},
        )
    harness_type = context.harness_manager.get(
        payload.harness_id
    ).harness_type
    try:
        create_input = payload.to_input(harness_type.defaults())
    except (ValueError, TypeError) as exc:
        raise ApiError(400, "request_error", str(exc)) from exc
    result = await create_session_service(create_input)
    return CreateSessionResponse(
        request_id=request.state.request_id,
        status=result.status,
        context=dict(result.context),
        config=dict(result.config),
    )


@router.post("/get", response_model=GetSessionResponse)
async def get_session(
    request: Request, payload: GetSessionRequest
) -> GetSessionResponse:
    result = await get_session_service(payload.session_id, payload.return_contains)
    return GetSessionResponse(request_id=request.state.request_id, **result)


@router.post("/abort", response_model=AbortSessionResponse)
async def abort_session(
    request: Request, payload: AbortSessionRequest
) -> AbortSessionResponse:
    result = await abort_session_service(payload.session_id)
    return AbortSessionResponse(request_id=request.state.request_id, **result)
