"""The process-wide engine runtime: ledger, step runner, graph, clock, workflow statuses and
The platform's word on a schedule.

The service and the workflow steps read it through :func:`current`; tests install their own
with :func:`configure`. Without configuration it is built from the environment on first use.
"""

from __future__ import annotations

import asyncio
import os
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from segmentstream.engine.core import Graph
from segmentstream.engine.ledger import Ledger, MemoryLedger, PostgresLedger
from segmentstream.engine.limits import (
    DEFAULT_LEASE_SECONDS,
    FUNCTION_MAX_DURATION_SECONDS,
    LAUNCHES_PER_TICK,
    LEASE_MARGIN_SECONDS,
    LEG_BUDGET_SECONDS,
    MAX_QUIET_SLEEP_SECONDS,
    PUBLICATION_POLL_SECONDS,
    PUBLICATION_WAIT_SECONDS,
    RECOVERY_BUDGET_SECONDS,
    TABLE_PUBLICATION_LIMIT,
)
from segmentstream.engine.platform_events import (
    Delivery,
    platform_deliver_event,
    platform_report_outcome,
)
from segmentstream.engine.project import Project, load_project
from segmentstream.engine.runner import StepRunner
from segmentstream.warehouse._configuration import WAREHOUSE_NAMESPACE_PREFIX_ENV

DATABASE_URL_ENV = "SEGMENTSTREAM_ENGINE_DATABASE_URL"
PIPELINE_DIR_ENV = "SEGMENTSTREAM_PIPELINE_DIR"
TICK_SECONDS_ENV = "SEGMENTSTREAM_ENGINE_TICK_SECONDS"
MIGRATE_ENV = "SEGMENTSTREAM_ENGINE_MIGRATE"
DEFAULT_TICK_SECONDS = 15.0


async def workflow_run_status(workflow_run_id: str) -> str:
    """What the Workflow SDK says of a run: pending, running, completed, failed or cancelled.

    ``missing`` when the SDK has no record of the run, which the Vercel world answers with a
    404 and the local world with a plain error naming the run.
    """
    from vercel import workflow
    from vercel.workflow.errors import WorkflowWorldError

    try:
        return str(await workflow.get_run(workflow_run_id).status())
    except WorkflowWorldError as error:
        if getattr(error, "status", None) == 404:
            return "missing"
        raise
    except RuntimeError as error:
        if str(error) == f"Run {workflow_run_id} not found":
            return "missing"
        raise


async def platform_schedule_state(name: str) -> str | None:
    """What the platform answers of a schedule, asked when one of its ticks is due: ``active`` when
    it may fire, otherwise why not (see
    :func:`segmentstream._deployment_credentials.schedule_state`).

    ``None`` for a service that is not deployed (``VERCEL_ENV`` is not set): a local or development
    one, where no cron fires, starts a due tick as it always has. A deployed service asks the
    platform on every call, and a failure to get its answer is raised, so that no run starts while
    the pause state is unknown; a deployed service whose identity is incomplete or invalid cannot
    ask, and fails the same way.
    """
    from segmentstream._deployment_credentials import (
        DEPLOYED_ENV,
        DeploymentIdentity,
        schedule_state,
    )

    if not os.environ.get(DEPLOYED_ENV):
        return None
    # The request blocks; the service's event loop keeps serving meanwhile.
    return await asyncio.to_thread(schedule_state, DeploymentIdentity.from_environment(), name)


async def platform_report_schedule_tick(
    name: str, tick: datetime, run_id: str | None, reason: str | None
) -> str:
    """Reports to the platform what a deployed service did with a due tick the platform said may
    fire: started the run ``run_id``, or failed to start one for ``reason`` (see
    :func:`segmentstream._deployment_credentials.report_schedule_tick`). The platform records it as
    the schedule's tick and answers the schedule's state; a failure to report is raised.
    """
    from segmentstream._deployment_credentials import DeploymentIdentity, report_schedule_tick

    return await asyncio.to_thread(
        report_schedule_tick,
        DeploymentIdentity.from_environment(),
        name,
        tick,
        run_id=run_id,
        reason=reason,
    )


@dataclass
class Runtime:
    ledger: Ledger
    runner: StepRunner
    graph: Graph
    project: Project | None = None
    tick_seconds: float = DEFAULT_TICK_SECONDS
    lease_seconds: float = DEFAULT_LEASE_SECONDS
    migrate: bool = False
    #: Whether the start-up migration folds a Dagster import into the ledger: everywhere but in a
    #: development session, whose datasets carry a prefix and are not the ones Dagster built.
    # @legacy pipeline-engine.dagster-materialization-import
    adopt_dagster: bool = True
    #: The seats of each warehouse table's publication pool: commits into one table at once.
    table_publication_limit: int = TABLE_PUBLICATION_LIMIT
    #: How long into an attempt its worker may still wait for a publication seat.
    publication_wait_seconds: float = PUBLICATION_WAIT_SECONDS
    #: How often a worker waiting for a publication seat asks again, on average.
    publication_poll_seconds: float = PUBLICATION_POLL_SECONDS
    #: How long one read may spend following up the coordinators of its runs.
    recovery_budget_seconds: float = RECOVERY_BUDGET_SECONDS
    #: The most attempts one coordinator tick launches or follows up with a ledger write.
    launches_per_tick: int = LAUNCHES_PER_TICK
    #: How much of its invocation one leg of an attempt spends before it stops.
    leg_budget_seconds: float = LEG_BUDGET_SECONDS
    #: The longest a run's coordinator sleeps while its ticks find nothing changed.
    max_quiet_sleep_seconds: float = MAX_QUIET_SLEEP_SECONDS
    clock: Callable[[], datetime] = field(default=lambda: datetime.now(UTC))
    #: The worker's own monotonic clock, which paces its own work and nothing else: a leg's
    #: budget and its wait for a publication seat count on it.
    monotonic: Callable[[], float] = time.monotonic
    #: How the worker pauses its own work on that clock, from a step's thread.
    sleep: Callable[[float], None] = time.sleep
    #: The status of an attempt workflow, asked when the ledger has no outcome for its attempt.
    workflow_status: Callable[[str], Awaitable[str]] = workflow_run_status
    #: The platform's word on a schedule, asked when one of its ticks is due and before its run
    #: starts.
    schedule_state: Callable[[str], Awaitable[str | None]] = platform_schedule_state
    #: Tells the platform what became of a tick it said may fire: the run started, or the reason
    #: none did.
    report_schedule_tick: Callable[[str, datetime, str | None, str | None], Awaitable[str]] = (
        platform_report_schedule_tick
    )
    #: Delivers a job run's platform event to the workspace's own ontology service once, and says
    #: what came of it (see :mod:`segmentstream.engine.platform_events`).
    deliver_platform_event: Callable[[dict[str, object]], Awaitable[Delivery]] = (
        platform_deliver_event
    )
    #: Reports a job run's platform event to the platform once, and says what came of it.
    report_run_outcome: Callable[[dict[str, object]], Awaitable[Delivery]] = platform_report_outcome


_current: Runtime | None = None


def configure(runtime: Runtime | None) -> None:
    global _current
    _current = runtime


def current() -> Runtime:
    global _current
    if _current is None:
        _current = from_environment()
    return _current


def from_environment() -> Runtime:
    """The runtime a workspace's service gets: its project and its database from the environment."""
    from segmentstream.engine.execution import DefinitionsRunner

    url = os.environ.get(DATABASE_URL_ENV)
    ledger: Ledger = PostgresLedger(url) if url else MemoryLedger()
    project = load_project(Path(os.environ.get(PIPELINE_DIR_ENV, ".")))
    tick = float(os.environ.get(TICK_SECONDS_ENV, DEFAULT_TICK_SECONDS))
    return Runtime(
        ledger,
        DefinitionsRunner(project),
        project.graph(),
        project,
        max(tick, 1.0),
        migrate=os.environ.get(MIGRATE_ENV, "") in ("1", "true", "yes"),
        # @legacy pipeline-engine.dagster-materialization-import
        adopt_dagster=not os.environ.get(WAREHOUSE_NAMESPACE_PREFIX_ENV),
    )


__all__ = [
    "DEFAULT_LEASE_SECONDS",
    "DEFAULT_TICK_SECONDS",
    "FUNCTION_MAX_DURATION_SECONDS",
    "LAUNCHES_PER_TICK",
    "LEASE_MARGIN_SECONDS",
    "LEG_BUDGET_SECONDS",
    "MAX_QUIET_SLEEP_SECONDS",
    "PUBLICATION_POLL_SECONDS",
    "PUBLICATION_WAIT_SECONDS",
    "RECOVERY_BUDGET_SECONDS",
    "TABLE_PUBLICATION_LIMIT",
    "Runtime",
    "platform_schedule_state",
    "configure",
    "current",
    "from_environment",
    "workflow_run_status",
]
