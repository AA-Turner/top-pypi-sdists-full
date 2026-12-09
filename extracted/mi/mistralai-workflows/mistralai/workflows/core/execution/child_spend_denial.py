"""Tells a parent workflow when Billing denied its child.

Billing's spend check lets a denied child start, tagged with the ``billing_denied`` memo, then terminates it before any
worker runs it. The parent's history records the child as terminated without a reason, so the parent asks Temporal for
the child's memo, once the child is terminated.
"""

from datetime import timedelta

import temporalio.activity
import temporalio.common
import temporalio.workflow
from temporalio.converter import PayloadConverter
from temporalio.exceptions import ActivityError, ChildWorkflowError, TerminatedError

from mistralai.workflows.core.activity import activity
from mistralai.workflows.core.config.config import INTERNAL_ACTIVITY_PREFIX
from mistralai.workflows.core.utils.contextvars import unwrap_contextual_result
from mistralai.workflows.exceptions import ChildWorkflowSpendDeniedError

# The memo key of a denied child, with Billing's reason as its value: spendCheckDenialMemo in the Temporal server.
SPEND_CHECK_DENIAL_MEMO = "billing_denied"
# Histories recorded before the lookup replay without it.
_CHILD_SPEND_DENIAL_PATCH = "child-spend-denial"
_LOOKUP_RETRY_POLICY = temporalio.common.RetryPolicy(maximum_attempts=3)


@activity(name=f"{INTERNAL_ACTIVITY_PREFIX}child_spend_denial", _allow_reserved_name=True)
async def _child_spend_denial(workflow_id: str, run_id: str) -> str | None:
    handle = temporalio.activity.client().get_workflow_handle(workflow_id, run_id=run_id)
    description = await handle.describe()
    payload = description.raw_description.workflow_execution_info.memo.fields.get(SPEND_CHECK_DENIAL_MEMO)
    if payload is None:
        return None
    return PayloadConverter.default.from_payload(payload, str) or None


async def explain_child_failure(error: ChildWorkflowError) -> ChildWorkflowError:
    """The error to raise for a child's failure: ``error``, or a ChildWorkflowSpendDeniedError when Billing denied it.

    Only a terminated child is looked up. When the lookup fails, the child's own error is raised.
    """
    if not isinstance(error.cause, TerminatedError) or not temporalio.workflow.patched(_CHILD_SPEND_DENIAL_PATCH):
        return error
    try:
        raw_reason = await temporalio.workflow.execute_local_activity(
            _child_spend_denial,
            args=[error.workflow_id, error.run_id],
            start_to_close_timeout=timedelta(seconds=10),
            retry_policy=_LOOKUP_RETRY_POLICY,
        )
    except ActivityError:
        return error
    _, reason = unwrap_contextual_result(raw_reason)
    if not reason:
        return error
    return ChildWorkflowSpendDeniedError(error, reason)
