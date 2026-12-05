"""Read a customer's current completion headers from Albe before a Workflow model completion."""

import asyncio
import time
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from http import HTTPStatus
from typing import Final, get_args

import httpx
import temporalio.exceptions
import temporalio.workflow
from pydantic import BaseModel, ConfigDict, StrictBool, ValidationError
from temporalio.exceptions import ApplicationError

import mistralai.workflows as workflows
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app import config
from mistralai.vibe_agents.sdk.app.worker import runtime_metrics

logger = get_logger(__name__)

_ORG_TIER_RANK: Final[dict[str, int]] = {tier: rank for rank, tier in enumerate(get_args(wire.OrgTier))}
_USER_READ_DEADLINE_SECONDS: Final = 5
# How long a Turn start's read of the completion headers may serve the Turn's first model call, in Workflow time
# (`CompletionHeadersReader.prefetch`).
PREFETCHED_HEADERS_MAX_AGE_SECONDS = 2.0


class CustomerMetadata(BaseModel):
    """What Albe records about a customer that the completion gateway needs on every model call."""

    model_config = ConfigDict(extra="ignore", frozen=True)

    capture_training_data_opt_in: bool | None = None
    capture_training_data_opt_out: bool | None = None
    capture_training_data_vibe: bool | None = None
    internal: bool | None = None
    is_labs_enabled: bool | None = None
    is_observability_disabled: bool | None = None
    no_log: bool | None = None

    def customer_headers(self) -> dict[str, str]:
        """The compliance headers of the customer alone: every one but the Vibe training flag."""
        flags = {
            "x-internal-capture-training-data-opt-in": self.capture_training_data_opt_in,
            "x-internal-capture-training-data-opt-out": self.capture_training_data_opt_out,
            "x-internal-org-is-internal": self.internal,
            "x-internal-org-is-labs-enabled": self.is_labs_enabled,
            "x-internal-org-is-observability-disabled": self.is_observability_disabled,
            "x-internal-org-is-no-log": self.no_log,
        }
        return {name: str(value).lower() for name, value in flags.items() if value is not None}

    def vibe_training_header(self, *, user_opted_out_of_vibe: bool) -> dict[str, str]:
        """The Vibe training flag the public gateway adds for this customer and user, as Albe computes it.

        It is off when the customer or the user turned it off: the user has priority to opt out (Albe's
        `AuthService`).
        """
        vibe = self.capture_training_data_vibe is not False and not user_opted_out_of_vibe
        return {"x-internal-capture-training-data-vibe": str(vibe).lower()}


# When Albe cannot say, a model call must not go out unmarked: treat the customer as no-log and opted out of
# training data.
UNKNOWN_CUSTOMER = CustomerMetadata(capture_training_data_opt_out=True, capture_training_data_vibe=False, no_log=True)


@workflows.activity(retry_policy_max_attempts=3, start_to_close_timeout=timedelta(seconds=10))
async def fetch_customer_completion_headers(customer_id: str, user_id: str | None = None) -> dict[str, str]:
    """The customer's compliance flags, ZDR setting included, the Vibe training flag, and the gateway band.

    A customer Albe has no record of gets only the Vibe training flag, with Albe's default. The Vibe training
    flag is off when the customer or the user turned it off, and is left out without a user.

    A band the gateway cannot parse is left out, so the request keeps the lowest band it was built
    with: the gateway reads a missing or unknown tier as outranking every banded caller. Each attempt
    records one resolution outcome, so a retried failure counts once per attempt.
    """
    settings = config.get_app_settings()
    try:
        response, user_opted_out = await _read_customer_and_user(settings, customer_id, user_id)
        if response.status_code == HTTPStatus.NOT_FOUND:
            runtime_metrics.record_completion_org_tier("missing")
            if user_opted_out is None:
                return {}
            return CustomerMetadata().vibe_training_header(user_opted_out_of_vibe=user_opted_out)
        response.raise_for_status()
        metadata = _CustomerMetadata.model_validate(response.json())
    except Exception as error:
        runtime_metrics.record_completion_org_tier("error")
        if _answered_for_good(error):
            # Every attempt gets the same answer, so the Turn fails now rather than after the retries.
            raise ApplicationError(
                f"The identity service refused the customer's completion headers: {error}", non_retryable=True
            ) from error
        raise
    headers = metadata.customer_headers()
    if user_opted_out is not None:
        headers |= metadata.vibe_training_header(user_opted_out_of_vibe=user_opted_out)
    if metadata.tier is None:
        runtime_metrics.record_completion_org_tier("missing")
        return headers
    if metadata.tier in _ORG_TIER_RANK:
        headers["x-internal-org-tier"] = metadata.tier
        runtime_metrics.record_completion_org_tier("resolved", metadata.tier)
        return headers
    runtime_metrics.record_completion_org_tier("unknown")
    # OrgTier lags a band Albe added: its customers are scheduled as free.
    logger.warning("customer_org_tier_unknown", customer_id=customer_id, tier=metadata.tier)
    return headers


class CompletionHeadersReader:
    """Reads the caller's completion headers from Albe for each model call of a Session run.

    The headers hold compliance flags (no-log, training data) and the band, which the customer or the user can
    change at any time, so no answer serves two model calls: each call gets a read of its own, made just before
    it. In Workflow code the read is a short local activity (`read_completion_headers`), with no Activity round trip.

    A Turn start can ``prefetch``: the read then starts while the Turn start's posts keep the Workflow task
    open, and the Turn's first model call takes it instead of reading after them. Only the next call takes a
    prefetched read, and only within ``PREFETCHED_HEADERS_MAX_AGE_SECONDS`` of its start, so it is about as
    fresh as a read made just before that call; any other call reads again.

    Workflow code: hold one per Session run, as an attribute of an object that run owns, never in a module or a
    class, so that a read never serves another Session; a prefetched read serves only the customer and user it
    was made for. The clock is the Workflow's, so a replay makes the same reads.
    """

    def __init__(self) -> None:
        self._prefetched: _PrefetchedRead | None = None

    async def headers(self, customer_id: str, user_id: str | None) -> dict[str, str]:
        """The customer's current completion headers for ``user_id``, for one model call."""

        prefetched, self._prefetched = self._prefetched, None
        if (
            prefetched is not None
            and (prefetched.customer_id, prefetched.user_id) == (customer_id, user_id)
            and _session_clock() - prefetched.started_at < PREFETCHED_HEADERS_MAX_AGE_SECONDS
        ):
            # The call takes the prefetch's answer or its error, as from its own read. A cancelled call, such as
            # a stopped Turn's, cancels the read too: no other call takes it.
            return dict(await prefetched.read)
        return await read_completion_headers(customer_id, user_id)

    def prefetch(self, customer_id: str, user_id: str | None) -> None:
        """Start the read for the model call a Turn start is about to make, in place of any earlier prefetch."""

        if self._prefetched is not None:
            self._prefetched.read.cancel()
        read = asyncio.create_task(read_completion_headers(customer_id, user_id))
        # A prefetch no call takes must not log an unread error.
        read.add_done_callback(lambda done: done.cancelled() or done.exception())
        self._prefetched = _PrefetchedRead(customer_id, user_id, _session_clock(), read)


@dataclass(frozen=True, slots=True)
class _PrefetchedRead:
    customer_id: str
    user_id: str | None
    started_at: float
    read: asyncio.Task[dict[str, str]]


def _session_clock() -> float:
    # Workflow time in Workflow code, so a replay takes or skips a prefetched read as the first run did.
    return temporalio.workflow.time() if temporalio.workflow.in_workflow() else time.monotonic()


async def read_completion_headers(customer_id: str, user_id: str | None) -> dict[str, str]:
    """``fetch_customer_completion_headers`` for one model call: in Workflow code, first as a short local activity.

    A local activity runs in the worker that runs the Workflow task: the read costs no Temporal round trip, and it
    runs alongside the event posts that keep the task open, such as a Turn start's user message row, instead of
    after them. It also keeps the task open, so no Update result (a send's verdict, a stop, a steer) goes out
    while it runs: it gets one attempt, ended at ``LOCAL_READ_TIMEOUT``. When that attempt fails or times out, the
    call reads with the Activity, with its retries, which keeps no task open. Outside Workflow code, a plain call.
    """

    if not temporalio.workflow.in_workflow():
        return await fetch_customer_completion_headers(customer_id, user_id)
    try:
        with workflows.run_activities_locally():
            return await read_customer_completion_headers_locally(customer_id, user_id)
    except (ApplicationError, temporalio.exceptions.TimeoutError, temporalio.exceptions.ActivityError):
        # A failed local activity reaches Workflow code as its bare cause. The Activity decides the call's outcome,
        # as it did before there was a local read.
        return await fetch_customer_completion_headers(customer_id, user_id)


# Ends a local read's one attempt (`read_completion_headers`): about the 99th percentile of Albe's answers. An Update
# result never waits longer than this for Albe.
LOCAL_READ_TIMEOUT: Final = timedelta(milliseconds=850)


@workflows.activity(retry_policy_max_attempts=1, start_to_close_timeout=LOCAL_READ_TIMEOUT)
async def read_customer_completion_headers_locally(customer_id: str, user_id: str | None = None) -> dict[str, str]:
    """``fetch_customer_completion_headers`` in one short attempt, run as a local activity."""

    return await fetch_customer_completion_headers(customer_id, user_id)


def with_higher_band(headers: Mapping[str, str], band: wire.OrgTier | None) -> dict[str, str]:
    """``headers`` with ``band`` as the gateway band when it is higher than theirs. Headers without a band count as
    ``DEFAULT_ORG_TIER``, the band every request is built with. A blocked customer's ``pending`` is never lifted: the
    gateway refuses every call in it. Nor is a call lifted to ``godmode``, which skips the gateway's token limits:
    the Agents API never answers it, and an older or misconfigured one must not make a worker send it."""
    current = headers.get("x-internal-org-tier", wire.DEFAULT_ORG_TIER)
    if band is None or band == "godmode" or current == "pending" or _ORG_TIER_RANK[current] >= _ORG_TIER_RANK[band]:
        return dict(headers)
    return {**headers, "x-internal-org-tier": band}


def _answered_for_good(error: Exception) -> bool:
    """Whether Albe's answer cannot change on a retry: a client error other than a timeout or a rate limit,
    or a record this worker cannot read."""

    if isinstance(error, ValidationError):
        return True
    if not isinstance(error, httpx.HTTPStatusError):
        return False
    status = error.response.status_code
    return 400 <= status < 500 and status not in (HTTPStatus.REQUEST_TIMEOUT, HTTPStatus.TOO_MANY_REQUESTS)


async def _read_customer_and_user(
    settings: config.AppSettings, customer_id: str, user_id: str | None
) -> tuple[httpx.Response, bool | None]:
    try:
        async with asyncio.TaskGroup() as reads:
            customer_read = reads.create_task(_get_customer_metadata(settings, customer_id))
            user_read = reads.create_task(read_user_vibe_opt_out(customer_id, user_id)) if user_id else None
    except ExceptionGroup as group:
        raise group.exceptions[0] from None
    return customer_read.result(), user_read.result() if user_read is not None else None


async def _get_customer_metadata(settings: config.AppSettings, customer_id: str) -> httpx.Response:
    async with httpx.AsyncClient(timeout=5) as client:
        return await client.get(
            f"{settings.albe_api_url.rstrip('/')}/internal/customer-metadata/{customer_id}",
            headers=settings.albe_caller_headers,
        )


class _CustomerUserMetadata(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)

    capture_training_data_vibe: bool | None = None


async def read_user_vibe_opt_out(customer_id: str, user_id: str) -> bool:
    """Whether the user turned Vibe training off.

    When Albe fails, the user counts as opted out. Raises only when the worker has no name.
    """

    settings = config.get_app_settings()
    url = f"{settings.albe_api_url.rstrip('/')}/internal/customer-user-metadata/{customer_id}/{user_id}"
    # Read before the `try`, so a missing name raises. The `except` would treat it as an Albe failure.
    headers = settings.albe_caller_headers
    try:
        async with asyncio.timeout(_USER_READ_DEADLINE_SECONDS), httpx.AsyncClient(timeout=5) as client:
            response = await client.get(url, headers=headers)
        # Most users have no record: they keep the customer's choice, as on Albe's own path.
        if response.status_code == httpx.codes.NOT_FOUND:
            return False
        response.raise_for_status()
        return _CustomerUserMetadata.model_validate(response.json()).capture_training_data_vibe is False
    except Exception:
        logger.warning(
            "The identity service did not return the user's metadata: training-data use stays off",
            customer_id=customer_id,
            exc_info=True,
        )
        return True


class _CustomerMetadata(CustomerMetadata):
    # Albe's CustomerMetadata.from_db_entry forwards its nullable Boolean no_log column.
    no_log: StrictBool | None = None
    # Albe's APIKeyTier, which OrgTier restates.
    tier: str | None = None
