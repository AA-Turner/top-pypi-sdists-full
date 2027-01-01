from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from agent_server import __version__


class HealthResponse(BaseModel):
    healthy: bool
    version: str


router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(healthy=True, version=__version__)
