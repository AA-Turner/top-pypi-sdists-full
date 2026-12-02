"""The four calls a machine makes to its hub, in one place for both transports.

A machine says ``hello``, long-polls ``poll``, streams ``jobs/{id}/output``
and ends with ``jobs/{id}/finish``. They arrive either as HTTPS requests
(``/api/machine-agent/*``, ``api/routes/machines.py``) or as frames over a
connection the hub opened to the machine (``machines/channel.py``). Both call
``handle`` here, so the two transports cannot answer differently.

Errors are ``AgentApiError(status, detail)``: the HTTP route turns it into an
``HTTPException``, the channel sends the status and detail back in the reply,
and the machine treats 401/403 as "this machine is no longer joined" either way.
"""

from __future__ import annotations

import re
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from agntspace.machines.service import JobNotFound, MachineNotFound, MachineService

MACHINE_SCOPE = "machine"

_JOB_PATH = re.compile(r"^jobs/([A-Za-z0-9_-]{1,64})/(output|finish)$")


class AgentApiError(Exception):
    def __init__(self, status: int, detail: Any) -> None:
        super().__init__(str(detail))
        self.status = status
        self.detail = detail


class HelloRequest(BaseModel):
    info: dict[str, Any] = Field(default_factory=dict)


class PollRequest(BaseModel):
    heartbeat: dict[str, Any] = Field(default_factory=dict)
    wait: float | None = Field(None, ge=0, le=60)


class OutputRequest(BaseModel):
    output: str = Field("", max_length=1_000_000)


class FinishRequest(BaseModel):
    status: str = Field(..., pattern="^(succeeded|failed|cancelled)$")
    exit_code: int | None = None
    error: str = Field("", max_length=4000)


def public_machine(machine: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in machine.items() if k != "token_id"}


async def token_id_for(access: Any, raw_token: str) -> str:
    """The machine's raw token → its token id, or 401. Verified on every call."""
    if access is None:
        raise AgentApiError(503, "This AgntSpace cannot verify machines.")
    verified = await access.tokens.verify(raw_token) if raw_token else None
    if verified is None or verified.scope != MACHINE_SCOPE:
        raise AgentApiError(401, "A machine token is required (join with `agntspace machine join <code>`).")
    return str(verified.token_id)


async def _machine(svc: MachineService, token_id: str) -> dict[str, Any]:
    machine = await svc.machine_for_token(token_id)
    if machine is None:
        raise AgentApiError(403, "This machine is not registered (say hello first) or was removed from the hub.")
    return machine


async def hello(svc: MachineService, token_id: str, body: HelloRequest) -> dict[str, Any]:
    try:
        machine = await svc.register(token_id, body.info)
    except MachineNotFound as exc:
        raise AgentApiError(403, str(exc)) from exc
    return {"machine": public_machine(machine), "config": {"poll_wait_seconds": svc.config["poll_wait_seconds"]}}


async def poll(svc: MachineService, token_id: str, body: PollRequest) -> dict[str, Any]:
    machine = await _machine(svc, token_id)
    await svc.heartbeat(machine["id"], body.heartbeat)
    return await svc.poll(machine["id"], wait_seconds=body.wait)


async def output(svc: MachineService, token_id: str, job_id: str, body: OutputRequest) -> dict[str, Any]:
    machine = await _machine(svc, token_id)
    try:
        return await svc.append_output(machine["id"], job_id, body.output)
    except JobNotFound:
        raise AgentApiError(404, "No such job for this machine.") from None


async def finish(svc: MachineService, token_id: str, job_id: str, body: FinishRequest) -> dict[str, Any]:
    machine = await _machine(svc, token_id)
    try:
        job = await svc.finish(machine["id"], job_id, status=body.status, exit_code=body.exit_code, error=body.error)
    except JobNotFound:
        raise AgentApiError(404, "No such job for this machine.") from None
    return {"job": {k: job[k] for k in ("id", "status", "exit_code")}}


async def handle(svc: MachineService, token_id: str, path: str, body: Any) -> dict[str, Any]:
    """Dispatch one call by its path under ``/api/machine-agent/``."""
    data = body if isinstance(body, dict) else {}
    try:
        if path == "hello":
            return await hello(svc, token_id, HelloRequest(**data))
        if path == "poll":
            return await poll(svc, token_id, PollRequest(**data))
        match = _JOB_PATH.match(path)
        if match:
            job_id, verb = match.groups()
            if verb == "output":
                return await output(svc, token_id, job_id, OutputRequest(**data))
            return await finish(svc, token_id, job_id, FinishRequest(**data))
    except ValidationError as exc:
        raise AgentApiError(422, exc.errors(include_url=False, include_context=False)) from None
    raise AgentApiError(404, f"No machine call named {path!r}.")
