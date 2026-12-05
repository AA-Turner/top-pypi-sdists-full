from __future__ import annotations

import math
from datetime import timedelta

import httpx
from pydantic import BaseModel
from temporalio.exceptions import ApplicationError

from mistralai.workflows.core._registration.null_value_compat import call_stripping_nulls_on_rejection
from mistralai.workflows.core.activity import activity
from mistralai.workflows.core.auth.header_files import get_deployment_headers
from mistralai.workflows.core.config.config import INTERNAL_ACTIVITY_PREFIX
from mistralai.workflows.core.definition.workflow_definition import is_workflow_on_behalf_of
from mistralai.workflows.core.worker_client import borrow_worker_client, get_worker_client
from mistralai.workflows.worker_client.errors.no_response_error import NoResponseError
from mistralai.workflows.worker_client.errors.sdkerror import SDKError

REGISTER_EXECUTION_ACTIVITY_NAME = f"{INTERNAL_ACTIVITY_PREFIX}register_execution"

_RETRYABLE_STATUS_CODES = frozenset({408, 429})
_MAX_RETRY_AFTER_SECONDS = 60.0


def _is_transient(exc: Exception) -> bool:
    if isinstance(exc, (NoResponseError, httpx.TransportError)):
        return True
    return isinstance(exc, SDKError) and (exc.status_code >= 500 or exc.status_code in _RETRYABLE_STATUS_CODES)


def _retry_after(exc: Exception) -> timedelta | None:
    if not isinstance(exc, SDKError):
        return None
    try:
        seconds = float(exc.headers.get("retry-after", ""))
    except ValueError:
        return None
    if not math.isfinite(seconds) or seconds <= 0:
        return None
    return timedelta(seconds=min(seconds, _MAX_RETRY_AFTER_SECONDS))


class ExecutionRegistration(BaseModel):
    # Recorded in history so replay keeps the flag the run registered with.
    on_behalf_of: bool


@activity(name=REGISTER_EXECUTION_ACTIVITY_NAME, _allow_reserved_name=True)
async def _register_execution(
    temporal_workflow_id: str,
    temporal_run_id: str,
    workflow_name: str,
    task_queue: str,
    temporal_parent_workflow_id: str | None,
    temporal_root_workflow_id: str | None,
    execution_token_hash: str,
    search_key_metadata: dict[str, str | None] | None = None,
) -> bool | ExecutionRegistration:
    try:
        async with borrow_worker_client(lambda: get_worker_client(headers=get_deployment_headers())) as client:
            response = await call_stripping_nulls_on_rejection(
                lambda metadata: client.register_execution_async(
                    temporal_workflow_id=temporal_workflow_id,
                    temporal_run_id=temporal_run_id,
                    workflow_name=workflow_name,
                    task_queue=task_queue,
                    temporal_parent_workflow_id=temporal_parent_workflow_id,
                    temporal_root_workflow_id=temporal_root_workflow_id,
                    execution_token_hash=execution_token_hash,
                    search_key_metadata=metadata,
                ),
                search_key_metadata,
            )
    except Exception as exc:
        if not _is_transient(exc):
            raise ApplicationError(str(exc), type=type(exc).__name__, non_retryable=True) from exc
        retry_after = _retry_after(exc)
        if retry_after is None:
            raise
        raise ApplicationError(str(exc), type=type(exc).__name__, next_retry_delay=retry_after) from exc
    # Older servers omit it.
    if isinstance(response.on_behalf_of, bool):
        return ExecutionRegistration(on_behalf_of=response.on_behalf_of)
    return ExecutionRegistration(on_behalf_of=is_workflow_on_behalf_of(workflow_name))
