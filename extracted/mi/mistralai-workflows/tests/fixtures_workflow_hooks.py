from __future__ import annotations

from typing import Any, Literal

import temporalio.workflow
from pydantic import BaseModel
from temporalio.exceptions import ApplicationError

from mistralai.workflows import workflow
from mistralai.workflows.core.workflow_hooks import (
    CARRIED_STATE_HOOK,
    ENTRYPOINT_RETURNED_HOOK,
    RESTORE_CARRIED_STATE_HOOK,
)


class HookParams(BaseModel):
    mode: Literal["return", "raise", "continue_as_new"]


@workflow.define(name="test-entrypoint-returned-hook")
class EntrypointReturnedHookWorkflow:
    @workflow.entrypoint
    async def run(self, params: HookParams) -> str:
        if params.mode == "continue_as_new":
            workflow.continue_as_new(HookParams(mode="raise"))
        if params.mode == "raise":
            raise ApplicationError("body failed", non_retryable=True)
        return "returned"


def _hook_ran(self: Any) -> None:
    raise ApplicationError("hook ran", non_retryable=True)


setattr(EntrypointReturnedHookWorkflow, ENTRYPOINT_RETURNED_HOOK, _hook_ran)


SECRET = "carried-secret"
# An `EncryptedStrField`, which partial encryption encrypts; built by hand to keep its import out of the sandbox.
ENCRYPTED_SECRET = {"field_type": "__encrypted_str__", "data": SECRET}


class CarryParams(BaseModel):
    via_temporalio: bool = False
    continued: bool = False
    secret: dict[str, str]


@workflow.define(name="test-carried-state")
class CarriedStateWorkflow:
    restored: dict[str, Any] | None = None

    @workflow.entrypoint
    async def run(self, params: CarryParams) -> dict[str, Any]:
        if not params.continued:
            next_params = CarryParams(continued=True, secret=params.secret)
            if params.via_temporalio:
                temporalio.workflow.continue_as_new(next_params.model_dump())
            workflow.continue_as_new(next_params)
        return {"restored": self.restored, "continued_run_id": temporalio.workflow.info().continued_run_id}


def _carried_state(self: Any) -> dict[str, Any]:
    return {"from": temporalio.workflow.info().run_id, "secret": ENCRYPTED_SECRET}


def _restore_carried_state(self: Any, carried: dict[str, Any]) -> None:
    self.restored = carried


setattr(CarriedStateWorkflow, CARRIED_STATE_HOOK, _carried_state)
setattr(CarriedStateWorkflow, RESTORE_CARRIED_STATE_HOOK, _restore_carried_state)
