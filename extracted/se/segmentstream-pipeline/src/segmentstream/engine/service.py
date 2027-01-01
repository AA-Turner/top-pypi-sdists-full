"""The pipeline service: the engine's HTTP surface, served by FastAPI.

Locally it runs under ``uvicorn``; on Vercel it is the ``pipeline`` service of a workspace
deployment. Routes live under ``/api/pipeline``. Locally every caller is admitted. Deployed
(``VERCEL_ENV`` is set), every route requires a bearer token: the project's cron secret, as
Vercel's cron invocations send it, or a workload token SegmentStream signed for this service, as
The platform sends it with the run starts and reads it forwards (see
:mod:`segmentstream.engine.identity`).

Nothing in the service polls. A read of a run, or of a page of runs, first follows up the
coordinator of each run there that has not ended, by the Workflow SDK's word on its workflow
(see :func:`~segmentstream.engine.orchestration.reconcile_coordinator`), so a run whose
coordinator was lost is driven again once someone looks at it. The follow-up never makes the
read slow or fail: it gets the runtime's recovery budget, and when that runs out the read
answers with what it read and leaves the rest to the next read.
"""

from __future__ import annotations

import hmac
import json
import os
import sys
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Sequence
from contextlib import asynccontextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, Field

from segmentstream._deployment_credentials import SCHEDULE_ACTIVE
from segmentstream._runtime_context import RuntimeContextError
from segmentstream.authoring._declarations import AssetDeclaration
from segmentstream.engine import assets, identity, orchestration, runtime, schedules, workflows
from segmentstream.engine.core import PlanError
from segmentstream.engine.ledger import RunPage, RunRecord, RunSchedule
from segmentstream.engine.limits import READ_BUDGET_BYTES
from segmentstream.engine.project import Project, load_project
from segmentstream.engine.runtime import PIPELINE_DIR_ENV

PREFIX = "/api/pipeline"
#: Set by Vercel in every deployment; its presence is what makes the service require a secret.
DEPLOYED_ENV = "VERCEL_ENV"
#: The secret Vercel sends as a bearer token with each of the project's cron invocations.
CRON_SECRET_ENV = "CRON_SECRET"
#: The header Vercel sets on each function request: the deployment's OIDC token.
OIDC_TOKEN_HEADER = "x-vercel-oidc-token"
#: Run ids derived from a caller's idempotency key; schedule ticks derive theirs elsewhere.
_IDEMPOTENT_RUN_NAMESPACE = uuid.UUID("0b6f4f5e-3c55-4c8e-9a5e-2f7a6a1d9c41")
MAX_PAGE = 500
#: A run's view inside a start's or a cancellation's answer, which adds two ids and a state
#: around it: the budget of the service's large answers less a kilobyte for them.
_WRAPPED_RUN_BYTES = READ_BUDGET_BYTES - 1_024


def require_caller(request: Request) -> None:
    """Admits a deployed request with the project's cron secret or the platform's workload token.

    A deployed request also carries the deployment's Vercel OIDC token, with which the engine
    obtains Google and connection access from SegmentStream; its headers are registered with the
    Vercel SDK, which keeps the latest unexpired token for the steps that run later.
    """
    if not os.environ.get(DEPLOYED_ENV):
        return
    _register_request_headers(request)
    secret = os.environ.get(CRON_SECRET_ENV, "")
    supplied = request.headers.get("authorization", "")
    if secret and hmac.compare_digest(supplied.encode(), f"Bearer {secret}".encode()):
        return
    _require_platform(supplied)


def _require_platform(supplied: str) -> None:
    """Admits a workload token SegmentStream issued for this service, or refuses the request."""
    verifier = identity.current()
    scheme, _, token = supplied.partition(" ")
    if verifier is None or scheme != "Bearer" or not token:
        raise HTTPException(401, "unauthorized")
    try:
        verifier.verify(token)
    except identity.KeySetUnavailable as error:
        print(f"segmentstream engine: SegmentStream keys unavailable: {error}", file=sys.stderr)
        raise HTTPException(503, "identity_unavailable") from error
    except identity.TokenRefused as error:
        raise HTTPException(401, "unauthorized") from error


def _register_request_headers(request: Request) -> None:
    """Hands the request's OIDC token to the Vercel SDK, which caches it beyond this request."""
    token = request.headers.get(OIDC_TOKEN_HEADER)
    if not token:
        return
    try:
        from vercel.oidc import get_vercel_oidc_token_sync, set_headers
    except ImportError:
        return
    set_headers({OIDC_TOKEN_HEADER: token})
    try:
        # Reading it is what caches it process-wide, for steps outside this request's context.
        get_vercel_oidc_token_sync()
    except Exception:  # noqa: BLE001 - a missing or malformed token is refused where it is used
        return


def idempotent_run_id(key: str) -> str:
    """The id of the run a start with this idempotency key creates."""
    return str(uuid.uuid5(_IDEMPOTENT_RUN_NAMESPACE, key))


class StartRun(BaseModel):
    job: str | None = None
    assets: list[str] | None = None
    start_date: date | None = Field(default=None, alias="startDate")
    end_date: date | None = Field(default=None, alias="endDate")
    checks: bool = True
    #: Makes the start idempotent: the run id derives from it, so a repeated start returns the
    #: run the first one created, and one that asks for something else is refused.
    idempotency_key: str | None = Field(
        default=None, alias="idempotencyKey", min_length=1, max_length=200
    )

    model_config = {"populate_by_name": True}

    def run_id(self) -> str | None:
        return None if self.idempotency_key is None else idempotent_run_id(self.idempotency_key)

    def matches(self, record: RunRecord) -> bool:
        """Whether a recorded run is the one this start asks for."""
        selection = record.selection
        # A start records each asset once (see orchestration.start_run), so asking again with
        # the same assets, duplicates or not, asks for the same run.
        same_target = (
            record.job == self.job
            if self.job is not None
            else record.job is None and set(selection.assets) == set(self.assets or ())
        )
        return (
            same_target
            and selection.start == self.start_date
            and selection.end == self.end_date
            and selection.checks == self.checks
        )


def create_app(engine: runtime.Runtime | None = None) -> FastAPI:
    def current() -> runtime.Runtime:
        return engine if engine is not None else runtime.current()

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        rt = current()
        if rt.migrate:
            await rt.ledger.migrate(adopt_dagster=rt.adopt_dagster)
        yield

    app = FastAPI(
        title="SegmentStream pipeline engine",
        lifespan=lifespan,
        dependencies=[Depends(require_caller)],
    )

    _register_reads(app, current)
    _register_asset_reads(app, current)
    _register_run_reads(app, current)
    _register_runs(app, current)
    _register_schedules(app, current)
    return app


def _register_reads(app: FastAPI, current: Callable[[], runtime.Runtime]) -> None:
    @app.get(PREFIX)
    async def index() -> dict[str, Any]:
        graph = current().graph
        return {
            "service": "pipeline",
            "engine": "segmentstream",
            "assets": len(graph.assets),
            "jobs": sorted(graph.jobs),
        }

    @app.get(f"{PREFIX}/definitions")
    async def definitions() -> dict[str, Any]:
        graph = current().graph
        return {
            "assets": [
                {
                    "key": asset.key,
                    "kind": asset.kind,
                    "dependencies": list(asset.deps),
                    "partitioning": None if asset.calendar is None else asset.calendar.to_dict(),
                    "backfill": asset.backfill.to_dict(),
                    "retry": asset.retry.to_dict(),
                    "pool": asset.pool,
                }
                for asset in graph.assets.values()
            ],
            "checks": [{"asset": check.asset, "name": check.name} for check in graph.checks],
            "jobs": [{"name": job.name, "assets": list(job.assets)} for job in graph.jobs.values()],
            "poolLimits": dict(graph.pool_limits),
        }


def _register_asset_reads(app: FastAPI, current: Callable[[], runtime.Runtime]) -> None:
    """Assets, a daily asset's partitions and the lineage's execution, from the ledger.

    Asset keys contain slashes, so a key is the rest of the path; partitions have their own
    prefix so that no key is mistaken for a route.
    """

    @app.get(f"{PREFIX}/assets")
    async def list_assets() -> dict[str, object]:
        return await assets.assets_view(current())

    @app.get(f"{PREFIX}/assets/{{key:path}}")
    async def get_asset(key: str) -> dict[str, object]:
        try:
            return await assets.asset_view(current(), key)
        except assets.AssetNotFound as error:
            raise HTTPException(404, "Unknown asset.") from error

    @app.get(f"{PREFIX}/partitions/{{key:path}}")
    async def get_partitions(key: str) -> dict[str, object]:
        try:
            return await assets.partitions_view(current(), key)
        except assets.AssetNotFound as error:
            raise HTTPException(404, "Unknown asset.") from error

    @app.get(f"{PREFIX}/execution")
    async def get_execution() -> dict[str, object]:
        return await assets.execution_view(current())


async def _known(view: Awaitable[dict[str, Any]]) -> dict[str, Any]:
    """The view of a run that exists; an unknown run is answered 404."""
    try:
        return await view
    except orchestration.RunNotFound as error:
        raise HTTPException(404, "Unknown run.") from error


def _register_run_reads(app: FastAPI, current: Callable[[], runtime.Runtime]) -> None:
    @app.get(f"{PREFIX}/runs")
    async def list_runs(
        limit: int = 50,
        before: datetime | None = None,
        before_id: str | None = Query(default=None, alias="beforeId"),
        job: str | None = None,
        kind: Literal["job", "assets"] | None = None,
        idempotency_key: str | None = Query(default=None, alias="idempotencyKey"),
    ) -> dict[str, Any]:
        """Runs newest first; ``before`` and ``beforeId`` continue after a listed run."""
        if (before is None) != (before_id is None):
            raise HTTPException(400, "Give both before and beforeId, or neither.")
        rt = current()
        if idempotency_key is not None:
            record = await rt.ledger.get_run(idempotent_run_id(idempotency_key))
            records = [] if record is None else [record]
        else:
            page = RunPage(
                max(1, min(limit, MAX_PAGE)),
                None if before is None or before_id is None else (before, before_id),
                job,
                kind,
            )
            records = await rt.ledger.list_runs(page)
        records = await orchestration.reconcile_coordinators(rt, records, workflows.starter)
        return {"runs": await orchestration.list_view_of(records)}

    @app.get(f"{PREFIX}/runs/{{run_id}}")
    async def get_run(run_id: str) -> dict[str, Any]:
        return await _known(
            orchestration.followed_up_run_view(current(), run_id, workflows.starter)
        )

    @app.get(f"{PREFIX}/runs/{{run_id}}/steps")
    async def get_steps(run_id: str) -> dict[str, Any]:
        return await _known(orchestration.steps_view(current(), run_id))

    @app.get(f"{PREFIX}/runs/{{run_id}}/logs")
    async def get_logs(run_id: str) -> dict[str, Any]:
        return await _known(orchestration.logs_view(current(), run_id))

    @app.get(f"{PREFIX}/runs/{{run_id}}/steps/{{step_id:path}}/logs")
    async def get_step_log(run_id: str, step_id: str) -> dict[str, Any]:
        try:
            return await orchestration.log_view(current(), run_id, step_id)
        except orchestration.RunNotFound as error:
            raise HTTPException(404, "Unknown run or step.") from error


def _register_runs(app: FastAPI, current: Callable[[], runtime.Runtime]) -> None:
    @app.post(f"{PREFIX}/runs", status_code=202)
    async def start_run(body: StartRun) -> dict[str, Any]:
        if (body.job is None) == (not body.assets):
            raise HTTPException(400, "Give either a job or a list of assets.")
        rt = current()
        run_id = body.run_id()
        existing = None if run_id is None else await rt.ledger.get_run(run_id)
        if existing is None:
            try:
                record = await orchestration.start_run(
                    rt,
                    job=body.job,
                    assets=body.assets,
                    start=body.start_date,
                    end=body.end_date,
                    checks=body.checks,
                    starter=workflows.starter,
                    run_id=run_id,
                )
            except LookupError as error:
                raise HTTPException(404, str(error)) from error
            except (PlanError, ValueError) as error:
                raise HTTPException(422, str(error)) from error
        else:
            record = existing
        # A start with the same key that asks for another run, here or in a concurrent start.
        if not body.matches(record):
            raise HTTPException(409, "The idempotency key names a different run.")
        return {
            "runId": record.id,
            "workflowRunId": record.workflow_run_id,
            "state": record.state,
            "run": await orchestration.run_view(rt, record.id, limit=_WRAPPED_RUN_BYTES),
        }

    @app.post(f"{PREFIX}/runs/{{run_id}}/cancel", status_code=202)
    async def cancel_run(run_id: str) -> dict[str, Any]:
        try:
            rejection = await orchestration.cancel(current(), run_id, waker=workflows.waker)
        except orchestration.RunNotFound as error:
            raise HTTPException(404, "Unknown run.") from error
        if rejection is not None:
            raise HTTPException(409, rejection.detail)
        view = await orchestration.run_view(current(), run_id, limit=_WRAPPED_RUN_BYTES)
        return {"runId": run_id, "state": view["state"], "run": view}


def _register_schedules(app: FastAPI, current: Callable[[], runtime.Runtime]) -> None:
    """The cron route of each schedule.

    The platform owns a schedule's pause state. When a tick is due, and only then, the service asks
    the platform whether the schedule may fire (``Runtime.schedule_state``), on every call, before
    it starts the tick's run. A schedule the platform does not hold as active (paused, retired,
    unknown, or held for another deployment) starts nothing, and the call answers why. Without the
    platform's answer (the platform unreachable, a refusal, an invalid answer) nothing starts
    either, and the call fails with a 503: a run never starts while the pause state is unknown; a
    deployed service whose identity is incomplete or invalid cannot ask and fails the same way. A
    service that is not deployed, a local or development one, where no cron fires, asks nobody and
    starts the tick's run.

    Whoever starts a schedule's runs records its ticks. After a tick the platform said may fire, the
    service reports what it did (``Runtime.report_schedule_tick``): the run it started, or a machine
    reason none started (a plan's stable code, such as ``too_large``, else the class of the error).
    The platform records that as the schedule's tick. The report is sent once and never decides the
    call: one that fails is logged and the call answers as it would have. Nothing is reported for a
    tick that started nothing because the platform did not hold the schedule active or did not
    answer, nor by a service that is not deployed.
    """

    async def fire(name: str) -> dict[str, Any]:
        rt = current()
        declaration = next(
            (item for item in (rt.project.schedules if rt.project else ()) if item.name == name),
            None,
        )
        if declaration is None or declaration.job not in rt.graph.jobs:
            raise HTTPException(404, "schedule_not_found")
        tick = schedules.due_tick(rt.graph, declaration, rt.clock())
        if tick is None:
            return {"schedule": name, "runId": None}
        try:
            state = await rt.schedule_state(name)
        except RuntimeContextError as error:
            print(
                f"segmentstream engine: schedule {name} tick {tick.at.isoformat()} started "
                f"nothing; its state in SegmentStream is unknown: {error}",
                file=sys.stderr,
            )
            raise HTTPException(503, "schedule_state_unavailable") from error
        if state is not None and state != SCHEDULE_ACTIVE:
            print(
                f"segmentstream engine: schedule {name} tick {tick.at.isoformat()} started "
                f"nothing; SegmentStream holds it {state}",
                file=sys.stderr,
            )
            return {"schedule": name, "tick": tick.at.isoformat(), "runId": None, "reason": state}
        # Only a tick the platform said may fire is the platform's to record; a local service has no
        # platform.
        record = await _start_tick(rt, tick, report=state is not None)
        return {
            "schedule": name,
            "tick": tick.at.isoformat(),
            "runId": record.id,
            "state": record.state,
        }

    # Vercel's cron jobs call with GET; POST is the same tick for any other caller.
    app.add_api_route(f"{PREFIX}/schedules/{{name}}", fire, methods=["GET", "POST"])


async def _start_tick(rt: runtime.Runtime, tick: schedules.Tick, *, report: bool) -> RunRecord:
    """Starts the tick's run under its own run id and, when ``report``, tells the platform what
    became of it. A plan the engine refuses answers 422; any other failure is raised as it was."""
    try:
        record = await orchestration.start_run(
            rt,
            job=tick.job,
            assets=None,
            start=tick.start,
            end=tick.end,
            checks=True,
            starter=workflows.starter,
            run_id=tick.run_id,
            schedule=RunSchedule(tick.schedule, tick.at),
        )
    except Exception as error:
        if report:
            # A machine reason: a plan's stable code, else the error's class.
            reason = error.code if isinstance(error, PlanError) else type(error).__name__
            await _report_tick(rt, tick, reason=reason[:100])
        if isinstance(error, (PlanError, ValueError)):
            raise HTTPException(422, str(error)) from error
        raise
    if report:
        await _report_tick(rt, tick, run_id=record.id)
    return record


async def _report_tick(
    rt: runtime.Runtime,
    tick: schedules.Tick,
    *,
    run_id: str | None = None,
    reason: str | None = None,
) -> None:
    """Reports the tick's outcome once; a report that fails, or that the platform no longer records
    because the schedule stopped being active, is logged and changes nothing else."""
    try:
        state = await rt.report_schedule_tick(tick.schedule, tick.at, run_id, reason)
    except Exception as error:
        print(
            f"segmentstream engine: schedule {tick.schedule} tick {tick.at.isoformat()} is "
            f"not recorded in SegmentStream: {error}",
            file=sys.stderr,
        )
        return
    if state != SCHEDULE_ACTIVE:
        print(
            f"segmentstream engine: schedule {tick.schedule} tick {tick.at.isoformat()} is "
            f"not recorded in SegmentStream, which holds it {state}",
            file=sys.stderr,
        )


app = create_app()


def connection_keys(project: Project) -> list[str]:
    """The connection keys the project's assets declare, sorted and unique."""
    keys: set[str] = set()
    for asset in project.assets.values():
        declaration = asset.declaration
        if isinstance(declaration, AssetDeclaration):
            keys.update(declaration.options.connections)
            if declaration.destination is not None:
                keys.add(declaration.destination)
    return sorted(keys)


def main(argv: Sequence[str] | None = None) -> None:
    """``python -m segmentstream.engine.service``: serve locally with uvicorn.

    ``python -m segmentstream.engine.service connections`` prints the project's connection
    keys as JSON instead, which is how the CLI learns what to grant a session.
    """
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments == ["connections"]:
        project = load_project(Path(os.environ.get(PIPELINE_DIR_ENV, ".")))
        print(json.dumps(connection_keys(project)))
        return
    if arguments:
        raise SystemExit("Usage: python -m segmentstream.engine.service [connections]")
    import uvicorn

    uvicorn.run(
        "segmentstream.engine.service:app",
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "3200")),
    )


if __name__ == "__main__":
    main()
