"""The platform events the engine sends when a run of one of the workspace's jobs ends.

After a run's coordinator records the run's terminal state, it builds the run's event once and
delivers it to the workspace's own ontology service, whose platform triggers start workflows
for it (docs/ontology-platform-triggers-spec.md): ``job_run.succeeded`` or ``job_run.failed``.
It reports the same event to the platform, which emails the workspace's members when a
production job fails and stops when it succeeds again.
The event carries ids and codes only: the run, its job and, for a failure, the ids of the steps
that failed, never their errors, which only members allowed to read the run's logs see.

Nothing is sent for a cancelled run or for a run of assets outside a job. The engine sends every
other terminal event without first asking whether a trigger wants it: the workspace's service
answers from its deployment's manifest in memory when none does.

The event's id is derived from its type and the run, as backend-next derives a deployment
event's (``apps/backend-next/src/applications/core/usecases/platform-events.ts``), so every
delivery of a run's outcome carries the same id and the workspace admits it once per trigger.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import os
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Literal

import httpx

from segmentstream._ontology_credentials import OntologyCredentialsProvider

if TYPE_CHECKING:
    from segmentstream._deployment_credentials import DeploymentIdentity
from segmentstream.engine.core import Run, RunState, StepState
from segmentstream.engine.ledger import RunRecord

#: The events route of the workspace's ontology service, under its origin.
EVENTS_PATH = "api/ontology/workflows/events"
#: The failure code of a failed run, as the run's read reports it.
FAILURE_CODE = "pipeline_step_failed"
#: How long one delivery waits for the service's answer.
DELIVERY_TIMEOUT_SECONDS = 30.0

#: What one delivery came to: the service answered 2xx (``delivered``) or another final answer
#: (``refused``); it is worth another try (``retry``); or the service is not deployed, as in a
#: local engine, and nothing is sent (``skipped``).
Delivery = Literal["delivered", "refused", "retry", "skipped"]

_logger = logging.getLogger("segmentstream.engine.platform_events")


def event_id(event_type: str, subject_id: str) -> str:
    """An event's id: a UUID-shaped digest of its type and what it is about."""
    digest = hashlib.sha256(f"{event_type}:{subject_id}".encode()).hexdigest()
    return "-".join((digest[:8], digest[8:12], digest[12:16], digest[16:20], digest[20:32]))


def run_event(record: RunRecord, run: Run) -> dict[str, object] | None:
    """The event of a job run's terminal state; None for a run of assets outside a job, a
    cancelled run, or one that has not ended."""
    if record.job is None:
        return None
    if run.state is RunState.SUCCEEDED:
        event_type = "job_run.succeeded"
    elif run.state is RunState.FAILED:
        event_type = "job_run.failed"
    else:
        return None
    recorded = (record.updated_at or record.created_at).astimezone(UTC)
    event: dict[str, object] = {
        "id": event_id(event_type, record.id),
        "type": event_type,
        "at": _iso(recorded),
        "run": {"id": record.id, "job": record.job},
    }
    if event_type == "job_run.failed":
        event["failure"] = {
            "code": FAILURE_CODE,
            # In plan order, as the run's read lists its steps.
            "steps": [
                str(step_id)
                for step_id, status in run.steps.items()
                if status.state is StepState.FAILED
            ],
        }
    return event


def delivery(status: int | None) -> Delivery:
    """What the service's answer means: no answer, a 408, a 429 and a 5xx are worth another try;
    any other answer is final."""
    if status is None or status in (408, 429) or status >= 500:
        return "retry"
    return "delivered" if 200 <= status < 300 else "refused"


async def platform_deliver_event(event: dict[str, object]) -> Delivery:
    """Delivers ``event`` once to the workspace's own ontology service, with the engine's workload
    token for it, and says what came of it. Never raises: a failure to obtain the token or to
    reach the service is worth another try.

    ``skipped`` for a service that is not deployed (``VERCEL_ENV`` is not set): a local engine
    has no ontology service to deliver to.
    """
    from segmentstream._deployment_credentials import DEPLOYED_ENV

    if not os.environ.get(DEPLOYED_ENV):
        return "skipped"
    # The request blocks; the service's event loop keeps serving meanwhile.
    return await asyncio.to_thread(_post, event)


def _post(
    event: dict[str, object],
    provider: OntologyCredentialsProvider | None = None,
    transport: httpx.BaseTransport | None = None,
) -> Delivery:
    """One delivery, with the credentials of ``provider``, by default the deployment's."""
    from segmentstream._deployment_credentials import DeploymentCredentialsProvider

    try:
        credentials = (
            provider or DeploymentCredentialsProvider.from_environment()
        ).get_ontology_credentials()
        with httpx.Client(
            timeout=DELIVERY_TIMEOUT_SECONDS,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client:
            answer = client.post(
                f"{credentials.ontology_url}{EVENTS_PATH}",
                content=json.dumps({"event": event}),
                headers={
                    "Authorization": f"Bearer {credentials.access_token}",
                    "Content-Type": "application/json",
                },
            )
        status: int | None = answer.status_code
    except Exception as error:  # noqa: BLE001 - any failure to deliver is worth another try
        # The type only: a cause may quote the request it failed on.
        _logger.warning(
            "Could not deliver platform event %s (%s): %s",
            event.get("id"),
            event.get("type"),
            type(error).__name__,
        )
        return "retry"
    outcome = delivery(status)
    (_logger.info if outcome == "delivered" else _logger.warning)(
        "Platform event %s (%s) of run %s: %s, %s",
        event.get("id"),
        event.get("type"),
        _run_id(event),
        status,
        outcome,
    )
    return outcome


async def platform_report_outcome(event: dict[str, object]) -> Delivery:
    """Reports ``event`` once to the platform, which tells the workspace's members about a
    production job that failed (see
    :func:`segmentstream._deployment_credentials.report_run_outcome`), and says what came of it.
    Never raises: an unavailable platform is worth another try, and any other failure is final.

    ``skipped`` for a service that is not a production deployment (``VERCEL_ENV`` is not
    ``production``): a preview's or a local engine's runs are nobody else's concern, and the
    platform takes reports from production only.
    """
    from segmentstream._deployment_credentials import DEPLOYED_ENV

    if os.environ.get(DEPLOYED_ENV) != "production":
        return "skipped"
    # The request blocks; the service's event loop keeps serving meanwhile.
    return await asyncio.to_thread(_report, event)


def _report(event: dict[str, object], identity: DeploymentIdentity | None = None) -> Delivery:
    """One report, with ``identity``, by default the deployment's."""
    from segmentstream._deployment_credentials import (
        DeploymentIdentity,
        SegmentStreamUnavailableError,
        report_run_outcome,
    )
    from segmentstream._runtime_context import RuntimeContextError

    try:
        report_run_outcome(identity or DeploymentIdentity.from_environment(), event)
    except SegmentStreamUnavailableError as error:
        # The SDK's own message: SegmentStream's status, error code and request id, which find
        # the platform's record of the request.
        _logger.warning(
            "Could not report run %s (%s) to SegmentStream: %s",
            _run_id(event),
            event.get("type"),
            error,
        )
        return "retry"
    except RuntimeContextError as error:
        _logger.warning(
            "SegmentStream refused the report of run %s (%s): %s",
            _run_id(event),
            event.get("type"),
            error,
        )
        return "refused"
    except Exception as error:  # noqa: BLE001 - a report never fails the run's coordinator
        # The type only: another error's message may quote the request it failed on.
        _logger.warning(
            "Could not report run %s (%s) to SegmentStream: %s",
            _run_id(event),
            event.get("type"),
            type(error).__name__,
        )
        return "refused"
    return "delivered"


def undelivered(event: dict[str, object]) -> None:
    """Logs an event every try failed to deliver."""
    _logger.error(
        "Platform event %s (%s) of run %s was not delivered.",
        event.get("id"),
        event.get("type"),
        _run_id(event),
    )


def _run_id(event: dict[str, object]) -> object:
    run = event.get("run")
    return run.get("id") if isinstance(run, dict) else None


def _iso(moment: datetime) -> str:
    """ISO 8601 in UTC to the millisecond, as the platform writes times: ``…T10:00:00.000Z``."""
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")


__all__ = [
    "DELIVERY_TIMEOUT_SECONDS",
    "EVENTS_PATH",
    "FAILURE_CODE",
    "Delivery",
    "delivery",
    "event_id",
    "platform_deliver_event",
    "run_event",
    "undelivered",
]
