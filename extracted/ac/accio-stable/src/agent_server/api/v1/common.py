from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

class ErrorResponse(StrictModel):
    request_id: str
    error: str
    message: str
    details: Optional[dict[str, Any]] = None


class UsageResponse(StrictModel):
    total_tokens: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    steps: int = 0
    tool_calls: int = 0


class BackendResponse(StrictModel):
    type: str
    backend_session_id: Optional[str] = None
