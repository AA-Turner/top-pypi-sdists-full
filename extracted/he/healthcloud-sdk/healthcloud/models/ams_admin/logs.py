"""Strict read model for the AMS agent activity-log route."""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, StrictStr, field_validator

__all__ = ["AgentLogEntry"]


class AgentLogEntry(BaseModel):
    """One entry of ``GET /agents/{agent_id}/logs``.

    Grounded in the server's ``agent_logger._entry``, which writes exactly
    ``{kind, detail, agent_id, ts}``: ``kind`` is one of ``user_message``,
    ``tool_call``, ``tool_result``, ``assistant_message`` or ``system``; ``detail``
    is the raw WSS message text that produced the entry (the user's message, the
    model's output or a tool payload); ``agent_id`` repeats the ID the caller
    already passed; ``ts`` is an ISO-8601 UTC timestamp.

    ``detail`` is modelled because it is part of the served shape, never because
    it is safe to print: it is user- and model-written free text and the PHI
    carrier on this surface. Projection to public output happens in the CLI,
    which drops it. The entry is the raw ``list[dict]`` member (the route has no
    ``response_model``), so unknown keys are ignored and a nullable/absent
    ``detail`` is accepted rather than failing the whole list.
    """

    model_config = ConfigDict(extra="ignore", strict=True)

    kind: StrictStr
    detail: StrictStr | None = None
    agent_id: StrictStr | None = None
    ts: StrictStr

    @field_validator("kind", "ts")
    @classmethod
    def _required_nonblank_strings(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("required log-entry fields must be nonblank strings")
        return value
