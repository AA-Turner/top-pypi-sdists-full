"""A root Session's user's own completion band, read once per run from the Agents API, for a worker with
``sends_user_training_choice``.

The read starts as the Session opens, through the ``read_user_org_tier`` Session procedure, and each model call
sends the higher of the user's band and the customer's. Without an answer, the customer's band applies.
"""

import asyncio
from collections.abc import Awaitable, Callable, Mapping
from typing import Final
from uuid import UUID

import temporalio.exceptions
import temporalio.workflow

from mistralai.vibe.harness.runtime.hosts.workflows.session import workflow_is_replaying
from mistralai.vibe.harness.runtime.logging import get_logger
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app.worker import customer_metadata, runtime_metrics
from mistralai.vibe_agents.sdk.app.worker.control_plane import ActivitySessionControlPlane

logger = get_logger(__name__)

# Bounds the wait of the first model call, also while the Activity waits for a worker.
DEADLINE_SECONDS: Final = 15


def with_user_org_tier(
    customer_headers: Callable[[], Awaitable[Mapping[str, str]]],
    control_plane: ActivitySessionControlPlane,
    session_id: UUID,
) -> Callable[[], Awaitable[Mapping[str, str]]]:
    """Start reading the user's band, and return the completion headers provider that sends the higher band.

    Workflow code: call it in the Session's Workflow, where the read runs as a task of its own.
    """
    user_org_tier = asyncio.create_task(read_user_org_tier(control_plane, session_id))

    async def headers() -> Mapping[str, str]:
        # Read alongside the band, so a call made while the band is pending waits for one read, not both.
        customer = asyncio.ensure_future(customer_headers())
        try:
            # Shielded: a cancelled model call, such as a stopped Turn's, must not cancel the read every later
            # call needs.
            band = await asyncio.shield(user_org_tier)
        except BaseException:
            customer.cancel()
            raise
        return customer_metadata.with_higher_band(await customer, band)

    return headers


async def read_user_org_tier(control_plane: ActivitySessionControlPlane, session_id: UUID) -> wire.OrgTier | None:
    """The Session's user's own band; None when the Agents API cannot say, so the customer's band applies."""
    deadline = asyncio.timeout(DEADLINE_SECONDS)
    try:
        async with deadline:
            read = await control_plane.read_user_org_tier(wire.ReadUserOrgTierRequest(session_id=session_id))
    except Exception as error:
        # The deadline cancels the Activity, whose cancellation then surfaces as an ActivityError: that is no answer.
        if not deadline.expired() and (
            temporalio.exceptions.is_cancelled_exception(error)
            or isinstance(error, temporalio.workflow.NondeterminismError)
        ):
            raise
        if not workflow_is_replaying():
            logger.warning(
                "Could not read the user's completion band",
                agent_session_id=str(session_id),
                deadline_expired=deadline.expired(),
                exc_info=True,
            )
        runtime_metrics.record_user_org_tier_read("failed")
        return None
    runtime_metrics.record_user_org_tier_read("no_band" if read.org_tier is None else "band", read.org_tier or "")
    return read.org_tier
