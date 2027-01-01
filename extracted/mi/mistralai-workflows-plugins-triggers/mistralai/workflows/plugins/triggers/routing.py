from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator, Mapping
from datetime import timedelta
from typing import Any

import temporalio.exceptions
import temporalio.workflow
from mistralai.client import Mistral
from mistralai.client.errors import MistralError, NoResponseError
from mistralai.client.types import UNSET, OptionalNullable
from pydantic import BaseModel

from mistralai.workflows.client import get_mistral_client
from mistralai.workflows.core._logger import get_logger
from mistralai.workflows.core._registration.search_key_ingestion import _validate_and_coerce
from mistralai.workflows.core._registration.search_keys import SearchKeyValue
from mistralai.workflows.core.activity import activity
from mistralai.workflows.core.auth import RunAs
from mistralai.workflows.core.config.config import INTERNAL_ACTIVITY_PREFIX
from mistralai.workflows.core.workflow import workflow
from mistralai.workflows.plugins.triggers.models.trigger_event import TriggerEvent
from mistralai.workflows.plugins.triggers.subscriber import EVENT_SIGNAL

ROUTE_ACTIVITY_NAME = f"{INTERNAL_ACTIVITY_PREFIX}route_trigger_event"
# The runs list accepts at most this many search key filters.
MAX_ROUTE_SEARCH_KEYS = 3
_PAGE_SIZE = 100
_RETRY_INTERVAL = timedelta(seconds=1)
_RETRYABLE_STATUS_CODES = frozenset({408, 429})

logger = get_logger(__name__)


class _Delivery(BaseModel):
    matched: int
    signalled: int


async def route(
    to: str,
    search_keys: Mapping[str, SearchKeyValue],
    event: TriggerEvent,
    *,
    retry_for: timedelta | float = timedelta(seconds=5),
) -> int:
    """Deliver a trigger event to the running executions of workflow `to` subscribed to `search_keys`.

    Call it from workflow code, typically the entrypoint of a router started by a trigger:

        @workflows.workflow.define(name="slack-thread-router")
        class SlackThreadRouter:
            @workflows.workflow.entrypoint
            async def run(self, event: slack.MessagePosted) -> int:
                return await route("slack-thread-agent", slack.thread_key(event), event)

    Executions are matched exactly on every key (`key==:value`, at most 3 keys) and each one receives the event as
    a `Subscriber` expects it. It never starts a workflow. When nothing matches, the lookup is retried every second
    for about `retry_for` (0 disables it), in case the subscriber is still saving its keys, then a warning is logged.

    The event must carry its `trigger`: subscribers drop redeliveries by its event id.

    Executions that ended in the meantime are skipped. Executions that reject the event are skipped with a warning,
    including on-behalf-of workflows: only their executor can signal them, which triggers don't support yet.

    Returns:
        The number of executions signalled.

    Raises:
        ApplicationError: Non-retryable, if the keys are invalid or the event has no `trigger`.
        ActivityError: If the API rejects the lookup.
    """
    search_key = _validate(search_keys, event)
    payload = _signal_payload(event)
    window = retry_for if isinstance(retry_for, timedelta) else timedelta(seconds=retry_for)
    deadline = workflow.now() + window
    while True:
        delivery = await _deliver_trigger_event(to, search_key, payload)
        if delivery.matched or workflow.now() >= deadline:
            break
        await workflow.sleep(_RETRY_INTERVAL)
    if not delivery.matched:
        temporalio.workflow.logger.warning(
            f"No running execution of {to!r} matches {search_key}: the trigger event was not delivered"
        )
    return delivery.signalled


def _validate(search_keys: Mapping[str, SearchKeyValue], event: TriggerEvent) -> list[str]:
    errors: list[str] = []
    if event.trigger is None:
        errors.append("route needs a trigger event: subscribers drop redeliveries by its event id.")
    # Checked before core's validation, whose errors name add_search_keys.
    if not isinstance(search_keys, Mapping):
        errors.append(f"route expects a mapping of search keys, got {type(search_keys).__name__}.")
    elif not 0 < len(search_keys) <= MAX_ROUTE_SEARCH_KEYS:
        errors.append(f"route takes 1 to {MAX_ROUTE_SEARCH_KEYS} search keys, got {len(search_keys)}.")
    if errors:
        raise temporalio.exceptions.ApplicationError("\n".join(errors), non_retryable=True)
    coerced = _validate_and_coerce(search_keys)
    missing = [f"`{key}` has no value to look up." for key, value in coerced.items() if value is None]
    if missing:
        raise temporalio.exceptions.ApplicationError("\n".join(missing), non_retryable=True)
    return [f"{key}==:{value}" for key, value in coerced.items()]


def _signal_payload(event: TriggerEvent) -> dict[str, Any]:
    payload = event.model_dump(mode="json", by_alias=True, exclude_unset=True)
    # A JSON raw body duplicates `body` and doubles the signal size; a form body (Slack interactions) is kept.
    if event.body is not None and _is_json(event.raw_body):
        payload.pop("raw_body", None)
    return payload


def _is_json(text: str | None) -> bool:
    if text is None:
        return False
    try:
        json.loads(text)
    except ValueError:
        return False
    return True


@activity(name=ROUTE_ACTIVITY_NAME, start_to_close_timeout=timedelta(minutes=1), _allow_reserved_name=True)
async def _deliver_trigger_event(to: str, search_key: list[str], payload: dict[str, Any]) -> _Delivery:
    client = get_mistral_client(run_as=RunAs.DEPLOYMENT)
    matched = signalled = 0
    forbidden: list[str] = []
    async for execution_ids in _running_executions(client, to, search_key):
        statuses = await asyncio.gather(*(_signal(client, execution_id, payload) for execution_id in execution_ids))
        matched += len(execution_ids)
        for execution_id, status in zip(execution_ids, statuses):
            if status is None:
                signalled += 1
            elif status == 403:
                forbidden.append(execution_id)
            elif status == 404:
                logger.info("Execution ended before the trigger event was delivered", execution_id=execution_id)
            else:
                logger.warning(
                    "Execution rejected the trigger event, is it a Subscriber?",
                    workflow=to,
                    execution_id=execution_id,
                    status_code=status,
                )
    if forbidden:
        _warn_forbidden(to, forbidden, await _is_on_behalf_of(client, to))
    return _Delivery(matched=matched, signalled=signalled)


def _is_transient(status_code: int) -> bool:
    return status_code >= 500 or status_code in _RETRYABLE_STATUS_CODES


async def _running_executions(client: Mistral, to: str, search_key: list[str]) -> AsyncIterator[list[str]]:
    page_token: OptionalNullable[str] = UNSET
    while True:
        try:
            page = await client.workflows.runs.list_runs_async(
                workflow_identifier=to,
                status="RUNNING",
                search_key=search_key,
                page_size=_PAGE_SIZE,
                next_page_token=page_token,
            )
        except MistralError as exc:
            if _is_transient(exc.status_code):
                raise
            raise temporalio.exceptions.ApplicationError(
                f"Looking up the running executions of {to!r} failed with status {exc.status_code}: {exc}",
                type=type(exc).__name__,
                non_retryable=True,
            ) from exc
        if page is None:
            return
        yield [execution.execution_id for execution in page.result.executions]
        page_token = page.result.next_page_token
        if not page_token:
            return


async def _signal(client: Mistral, execution_id: str, payload: dict[str, Any]) -> int | None:
    """Return the status code of a permanent rejection, or None once signalled."""
    try:
        await client.workflows.executions.signal_workflow_execution_async(
            execution_id=execution_id, name=EVENT_SIGNAL, input=payload
        )
    except MistralError as exc:
        if _is_transient(exc.status_code):
            raise
        # A delivered signal whose response doesn't parse still raises, with the 2xx status.
        if exc.status_code < 300:
            return None
        return exc.status_code
    return None


async def _is_on_behalf_of(client: Mistral, to: str) -> bool | None:
    # The flag is only on the registrations, not on the workflow or its runs.
    try:
        workflow_id = (await client.workflows.get_workflow_async(workflow_identifier=to)).workflow.id
        cursor: OptionalNullable[str] = UNSET
        while True:
            page = await client.workflows.get_workflow_registrations_async(workflow_id=workflow_id, cursor=cursor)
            if any(registration.definition.on_behalf_of for registration in page.workflow_registrations):
                return True
            cursor = page.next_cursor
            if not cursor:
                return False
    except (MistralError, NoResponseError) as exc:
        logger.warning("Could not check whether the workflow runs on behalf of its users", workflow=to, error=str(exc))
        return None


def _warn_forbidden(to: str, execution_ids: list[str], on_behalf_of: bool | None) -> None:
    if on_behalf_of:
        logger.warning(
            "Skipped executions of an on-behalf-of workflow: only their executor can signal them, "
            "which triggers don't support yet",
            workflow=to,
            execution_ids=execution_ids,
        )
        return
    logger.warning("Not allowed to signal executions", workflow=to, execution_ids=execution_ids)
