from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from agent_server.api.v1.turn.schemas import (
    AbortTurnResponse,
    GetTurnResponse,
    SubmitTurnRequest,
    SubmitTurnResponse,
    TurnIdentityRequest,
)
from agent_server.services.turn import (
    abort_turn as abort_turn_service,
    get_turn as get_turn_service,
    submit_turn as submit_turn_service,
)


router = APIRouter(prefix="/turn", tags=["turn"])


@router.post("/submit", response_model=SubmitTurnResponse)
async def submit_turn(request: Request, payload: SubmitTurnRequest) -> JSONResponse:
    result, status_code = await submit_turn_service(payload.model_dump())
    result["request_id"] = request.state.request_id
    return JSONResponse(status_code=status_code, content=jsonable_encoder(result))


@router.post("/get", response_model=GetTurnResponse)
async def get_turn(request: Request, payload: TurnIdentityRequest) -> GetTurnResponse:
    result = await get_turn_service(payload.session_id, payload.turn_id)
    return GetTurnResponse(request_id=request.state.request_id, **result)


@router.post("/abort", response_model=AbortTurnResponse)
async def abort_turn(
    request: Request, payload: TurnIdentityRequest
) -> AbortTurnResponse:
    result = await abort_turn_service(payload.session_id, payload.turn_id)
    return AbortTurnResponse(request_id=request.state.request_id, **result)
