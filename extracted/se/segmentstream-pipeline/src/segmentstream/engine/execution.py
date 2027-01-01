"""The step runner that executes a workspace's declarations.

A step loads its inputs through the warehouse resource, calls the author's function through
the SDK's own adapter (so results are validated exactly as under Dagster), and writes the result
through the resource: models and Ibis ingestions replace their dates or the whole table, row
ingestions stage their rows into one table per attempt, destinations deliver, checks answer:
a check that ran succeeds with its result, passed or not (see :func:`check_result`).
The author's function receives an :class:`EngineContext` where it annotated ``s.Context``.

A step that does not fit one function invocation runs as several legs of its attempt (see
``docs/pipeline-engine-continuation-spec.md``), each a call of :meth:`DefinitionsRunner.run`:

- A step that returns a table (a model, a check, an ingestion that returns a table) is replayed
  in each leg: its function is called again and its write follows, both with the attempt's
  warehouse :class:`~segmentstream.warehouse._journal.Journal` bound on the worker thread, so
  the warehouse jobs that finished in an earlier leg answer from the journal and the one that
  ran is waited on again. When the leg's budget ends a wait, the leg returns the journal's
  state; the step's end, whatever it is, drops the tables the journal still holds.
- A row ingestion calls its function once per page, as many times as the leg's budget allows,
  and stages every call's rows into the attempt's staging table
  (:class:`~segmentstream.warehouse._ingestion_legs.IngestionLeg`). A leg that stops with more
  to fetch returns the author's continuation beside the staging's state. A call that asks for
  a delay before the next (``continue_with(..., after_seconds=...)``) ends the leg there, and
  the leg returns the delay beside its continuation, for the attempt's workflow to wait. After
  the call that does not continue, the final validations and the publish run as journal calls
  too, so a leg that waits on them ends and the next goes on from the carried state without
  calling the function again.
- A destination runs in one invocation, as before: it is never called twice in an attempt.

A step's final write into the warehouse (a model's replacement, or its partition merge once
its dates are computed into staging; an ingestion's load into its target once its rows are
staged and validated) runs inside the request's publish fence for the target table, which the
warehouse enters only around the commit: it holds a seat of the table's publication pool and
the step's publication lock for the write's duration, and stops the step without writing when
the run no longer expects its attempt. The fence's publication names the write's warehouse
jobs and lists the step's older ones, which the warehouse waits for first, since a BigQuery job
runs to its end however its worker ends. A destination delivers from inside the author's
function, so nothing comes after it to fence.
"""

from __future__ import annotations

import io
import logging
import os
import time
import traceback
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager, redirect_stderr, redirect_stdout
from dataclasses import dataclass, field, replace
from datetime import date
from typing import Any

import anyio
import dagster as dg
import ibis.expr.types as ir

from segmentstream import _deadline
from segmentstream._deployment_credentials import attributed_to
from segmentstream._ingestion import IngestionResource
from segmentstream._retries import NonRetryableError
from segmentstream.authoring._continuation import (
    CallContinuation,
    Continuable,
    ContinuationRefused,
)
from segmentstream.authoring._declarations import AssetDeclaration
from segmentstream.authoring._execution import compute_adapter
from segmentstream.authoring._options import Partitioning
from segmentstream.engine.core import CheckResult, Output
from segmentstream.engine.limits import LOG_TAIL_LINES
from segmentstream.engine.project import Project, ProjectAsset, ProjectCheck
from segmentstream.engine.runner import (
    AttemptSuperseded,
    Carried,
    LegEnded,
    Publication,
    PublicationUnavailable,
    StepOutcome,
    StepRequest,
)
from segmentstream.warehouse._errors import WarehouseMaterializationError
from segmentstream.warehouse._ingestion_legs import IngestionLeg
from segmentstream.warehouse._journal import COMMIT, KINDS, Journal
from segmentstream.warehouse._leg import CLEANUP_SECONDS
from segmentstream.warehouse._publication import PublicationRefused
from segmentstream.warehouse._relations import RelationAddress, relation_from_asset_key
from segmentstream.warehouse._resource import WarehouseResource

ALLOW_DESTINATIONS_ENV = "SEGMENTSTREAM_ENGINE_ALLOW_DESTINATIONS"
_LOGGER_NAME = "segmentstream.engine.step"


class StepRefused(Exception):
    """A step the runner will not execute; never retried."""


@dataclass
class EngineContext(Continuable):
    """What authors reach through ``context`` on the SegmentStream engine.

    The attributes are the ones pipelines use from Dagster's context: ``log``,
    ``partition_keys``, ``run_id`` and ``add_output_metadata``; and ``continuation`` and
    ``continue_with``, with which a row ingestion's call asks for another (see
    :class:`~segmentstream.authoring._continuation.Continuable`).
    """

    run_id: str
    asset_key: str
    partition_keys: tuple[str, ...]
    log: logging.Logger
    output_metadata: dict[str, Any] = field(default_factory=dict)
    #: The continuation of the function's current call; the runner sets one for every call.
    _call: CallContinuation | None = field(default=None, repr=False, compare=False)

    # Only model calls get a publication fence and an identity for brokered writes.
    _model_step: StepRequest | None = field(default=None, repr=False, compare=False)
    _publish_model: Callable[[], AbstractContextManager[Any]] | None = field(
        default=None, repr=False, compare=False
    )

    def _call_continuation(self) -> CallContinuation | None:
        return self._call

    @property
    def partition_key(self) -> str:
        if len(self.partition_keys) != 1:
            raise ValueError("partition_key needs exactly one partition; use partition_keys.")
        return self.partition_keys[0]

    @property
    def partition_key_range(self) -> tuple[str, str]:
        if not self.partition_keys:
            raise ValueError("The step has no partitions.")
        return (self.partition_keys[0], self.partition_keys[-1])

    @property
    def has_partition_key(self) -> bool:
        return bool(self.partition_keys)

    def add_output_metadata(self, metadata: Mapping[str, Any]) -> None:
        self.output_metadata.update(metadata)


@dataclass(frozen=True)
class StepLog:
    """What a step wrote: a bounded tail of its output."""

    lines: tuple[str, ...]


def describe_error(error: BaseException) -> str:
    """The error and every cause behind it, so a wrapper never hides the reason."""
    parts: list[str] = []
    seen: set[int] = set()
    current: BaseException | None = error
    while current is not None and id(current) not in seen:
        seen.add(id(current))
        parts.append(f"{type(current).__name__}: {current}")
        current = current.__cause__ or (
            None if current.__suppress_context__ else current.__context__
        )
    return "; caused by ".join(parts)


class DefinitionsRunner:
    """Runs steps of a loaded project through the SDK's warehouse resource, leg by leg.

    A request's :attr:`~segmentstream.engine.runner.StepRequest.carried` engine part is this
    runner's own state and nothing else reads it: ``journal`` (a replayed step's journal),
    ``ingestion`` (a row ingestion's staging), ``legs`` (how many legs staged into it),
    ``longest`` (its longest call so far, in seconds) and ``publish`` (the journal of its final
    phase, once its last call returned).
    A step that fits one leg carries nothing.
    """

    def __init__(self, project: Project, warehouse: WarehouseResource | None = None) -> None:
        self._project = project
        self._warehouse = warehouse or project.warehouse or WarehouseResource()
        self.last_log: StepLog = StepLog(())

    @property
    def warehouse(self) -> WarehouseResource:
        return self._warehouse

    async def run(self, request: StepRequest) -> StepOutcome:
        # The author's code and the warehouse clients are synchronous; keep the event loop free.
        return await anyio.to_thread.run_sync(self._run, request)

    def _cancel_job(self, request: StepRequest, journal: Journal) -> bool:
        running = journal.running
        if running is None or running.connection_key is None:
            return self._warehouse.cancel_journaled_job(journal)
        from segmentstream.connections._ga4_bigquery import cancel_ga4_job

        with attributed_to(request.run_id):
            return cancel_ga4_job(request, running.connection_key, running.job_id)

    async def cancel(self, request: StepRequest) -> None:
        """Between two legs of a run being cancelled: asks BigQuery to cancel the job the
        carried journal says was running, best effort, waits a moment for it to stop, and reports
        a commit job ended to the step's publication when BigQuery says it is done, so its
        table's seat is freed.

        The attempt ends here, so once nothing of it still runs, the tables it made (scratch
        and staging tables, an ingestion's staging) are dropped, as at any step's end. A job
        not known to be done keeps its seat until the lease expires, as any job of unknown
        end, and its tables to their expiry. A row ingestion between two of its calls has
        nothing running.
        """
        engine = _engine_state(request)
        journal: Journal | None = None
        if "publish" in engine:
            journal = _carried_journal(request, engine, "publish")
        elif "journal" in engine:
            journal = _carried_journal(request, engine, "journal")
        running = None if journal is None else journal.running
        if journal is not None and running is not None:
            ended = await anyio.to_thread.run_sync(
                _within_leg(request, self._cancel_job), request, journal
            )
            if not ended:
                return
            if running.kind == COMMIT and request.publish is not None:
                await self._report_ended_within(request, journal, _allowance(request))
        await anyio.to_thread.run_sync(
            _within_leg(request, self._discard), request, engine, journal
        )

    async def _report_ended(self, request: StepRequest, journal: Journal) -> None:
        """Asks the publication for the journal's commit ids again, in order, as a later leg
        would, and reports each ended: every one of them is done."""
        assert request.publish is not None
        target = self._address(request.step.asset).qualified_name
        async with request.publish(target) as publication:
            for job_id, location in journal.commits():
                if await publication.next_id(location) != job_id:
                    return
                publication.ended(job_id)

    def _halt(
        self,
        request: StepRequest,
        journal: Journal | Callable[[], Journal],
        *,
        report: bool = True,
    ) -> None:
        """Stops the job an ending attempt's journal still runs, from the step's worker thread.

        When an attempt fails (or finds itself superseded) while a warehouse job of its journal
        runs (a commit an earlier leg submitted, a scratch or staging computation, a validation
        query of an ingestion's final phase), that job would otherwise run to its end, and a
        commit would change the target after the attempt was recorded failed. So, before the
        outcome is recorded, the worker asks BigQuery to cancel it, waits a moment for it to stop
        (see :meth:`WarehouseResource.cancel_journaled_job`), and reports a commit ended once
        BigQuery says it is done, so its table's seat is freed. Best effort: a worker that cannot
        reach BigQuery (its credentials failed, say) cancels nothing, and the job runs to its end.
        It never raises, so the attempt's own failure is what is recorded; ``journal`` may be
        given as what builds it from a carried state. A superseded attempt does not ``report``:
        the fence would renew its seat before refusing it, and a newer attempt waits for the job
        by asking BigQuery.
        """
        try:
            journal = journal if isinstance(journal, Journal) else journal()
        except Exception:  # noqa: BLE001 - a state no leg could go on from has nothing to stop
            logging.getLogger(_LOGGER_NAME).exception("Could not read a carried journal")
            return
        running = journal.running
        if running is None:
            return
        try:
            ended = self._cancel_job(request, journal)
            if report and ended and running.kind == COMMIT and request.publish is not None:
                anyio.from_thread.run(
                    self._report_ended_within, request, journal, _allowance(request)
                )
        except AttemptSuperseded:
            pass  # Superseded meanwhile: a newer attempt waits for the job itself.
        except Exception:  # noqa: BLE001 - the attempt's own outcome is what is recorded
            logging.getLogger(_LOGGER_NAME).exception(
                "Could not stop warehouse job %s of %s attempt %s",
                running.job_id,
                request.step.id,
                request.attempt,
            )
        else:
            if not ended:
                logging.getLogger(_LOGGER_NAME).warning(
                    "Warehouse job %s of %s attempt %s did not stop when asked; it runs to its end",
                    running.job_id,
                    request.step.id,
                    request.attempt,
                )

    async def _report_ended_within(
        self, request: StepRequest, journal: Journal, seconds: float
    ) -> None:
        """:meth:`_report_ended`, given up after ``seconds`` (:func:`_allowance`): a seat this
        leg cannot free in time waits for its lease."""
        with anyio.move_on_after(seconds):
            await self._report_ended(request, journal)

    def _discard(
        self, request: StepRequest, engine: Mapping[str, Any], journal: Journal | None
    ) -> None:
        """Drops what a cancelled attempt made; best effort, and its expiry covers the rest."""
        if journal is not None:
            self._warehouse.finish_journal(journal)
        state = engine.get("ingestion")
        if state is None:
            return
        try:
            leg = self._warehouse.ingestion_leg(
                address=self._address(request.step.asset),
                key=_attempt_key(request),
                leg=int(engine.get("legs") or 0) + 1,
                carried=state,
                run_id=request.run_id,
                asset_key=request.step.asset,
            )
            leg.discard()
        except Exception:  # noqa: BLE001 - the staging table expires on its own
            logging.getLogger(_LOGGER_NAME).exception(
                "Could not drop the staging of %s attempt %s", request.step.id, request.attempt
            )

    def _run(self, request: StepRequest) -> StepOutcome:
        buffer = _TailBuffer(LOG_TAIL_LINES)
        handler = logging.StreamHandler(buffer)
        handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
        logger = logging.getLogger(f"{_LOGGER_NAME}.{request.run_id}.{request.step.id}")
        logger.setLevel(logging.INFO)
        logger.propagate = True
        logger.addHandler(handler)
        try:
            with (
                attributed_to(request.run_id),
                # The leg's budget is the deadline of its work: a credential refresh and the
                # warehouse's requests about its jobs keep trying only within it, and the work
                # that ends the leg takes a deadline of its own from it.
                _deadline.within(None if request.budget is None else request.budget.work()),
                redirect_stdout(buffer),
                redirect_stderr(buffer),
            ):
                try:
                    return self._execute(request, logger)
                except AttemptSuperseded:
                    raise
                except StepRefused as error:
                    return StepOutcome(error=str(error), retryable=False)
                except ContinuationRefused as error:
                    # The same code would ask the same again: a failure that is not retried.
                    logger.error("%s", traceback.format_exc())
                    return StepOutcome(error=describe_error(error), retryable=False)
                except NonRetryableError as error:
                    # The author's code says asking again cannot help: recorded as any author
                    # failure is, and given up at once whatever the asset's policy allows.
                    logger.error("%s", traceback.format_exc())
                    return StepOutcome(error=describe_error(error), retryable=False)
                except WarehouseMaterializationError as error:
                    # The warehouse classified its cause: a rate or capacity limit, an internal
                    # error or a dropped connection passes and is retried under the asset's
                    # policy; a schema, SQL, permission or missing-table error does not, and
                    # neither does a replayed step that asked for another warehouse call.
                    logger.error("%s", traceback.format_exc())
                    return StepOutcome(error=describe_error(error), retryable=error.transient)
                except Exception as error:  # noqa: BLE001 - every author failure is reported
                    logger.error("%s", traceback.format_exc())
                    return StepOutcome(error=describe_error(error), retryable=True)
                except LegEnded as error:
                    # Every wait the budget ends is inside a block that ends the leg; one that
                    # escapes it has nothing to continue from, so the attempt fails retryably.
                    logger.error("%s", traceback.format_exc())
                    return StepOutcome(
                        error=f"The leg ended outside a warehouse call: {error}", retryable=True
                    )
        finally:
            logger.removeHandler(handler)
            self.last_log = StepLog(buffer.lines())

    def _execute(self, request: StepRequest, logger: logging.Logger) -> StepOutcome:
        step = request.step
        asset = self._project.assets.get(step.asset)
        if asset is None or not isinstance(asset.declaration, AssetDeclaration):
            raise StepRefused(f"{step.asset} is not an executable declaration of this project.")
        keys = tuple(step.keys)
        engine = _engine_state(request)
        if step.check is not None:
            return self._answered(request, asset, step.check, engine, logger)
        declaration = asset.declaration
        if declaration.concept == "destination" and not _destinations_allowed():
            raise StepRefused(
                f"{step.asset} is a destination; destinations are refused in this session."
            )
        context = self._context(request, declaration, keys, logger)
        # The arguments are built at the function's first call: for a step that is replayed,
        # with its journal bound, so the lookups of its inputs are calls of the journal and a
        # later leg holds them to the columns the first leg found.
        call = _Calls(
            self,
            declaration,
            context,
            lambda: self._arguments(declaration, asset, keys, request, context),
            request,
        )
        if declaration.concept == "destination":
            return self._deliver(request, asset, call)
        if declaration.concept == "ingestion" and "ingestion" in engine:
            return self._rows(request, asset, engine, call)
        rows: list[IngestionResource] = []

        def replay() -> tuple[Output, ...]:
            result = call(None)
            if isinstance(result, IngestionResource):
                # It returns rows: its calls are pages from here on, never replayed.
                rows.append(result)
                return ()
            call.last.requested(returned_rows=False)
            return self._write(declaration, asset, keys, result, request)

        outcome, kept = self._replayed(request, engine, replay, keep=lambda: bool(rows))
        if not rows:
            return outcome
        if kept is None:
            # The leg ended inside the first call, whose rows the next leg's call returns again.
            rows[0].close()
            return outcome
        return self._rows(request, asset, {}, call, rows[0], kept)

    def _context(
        self,
        request: StepRequest,
        declaration: AssetDeclaration,
        keys: tuple[str, ...],
        logger: logging.Logger,
    ) -> EngineContext:
        context = EngineContext(request.run_id, request.step.asset, keys, logger)
        if declaration.concept == "model":
            context._model_step = request
            context._publish_model = lambda: self._publish_model(request)
        return context

    @contextmanager
    def _publish_model(self, request: StepRequest) -> Iterator[Any]:
        address = self._address(request.step.asset)
        with _publishing(request, address.qualified_name) as jobs:
            if jobs is None:
                raise WarehouseMaterializationError("A GA4 write requires a publication.")
            yield self._warehouse._located(jobs, address)

    def _answered(
        self,
        request: StepRequest,
        asset: ProjectAsset,
        name: str,
        engine: Mapping[str, Any],
        logger: logging.Logger,
    ) -> StepOutcome:
        """A check step, replayed as a model is: its success carries the check's answer."""
        answers: list[CheckResult] = []

        def check() -> tuple[Output, ...]:
            outputs, answer = self._check(request, asset, name, tuple(request.step.keys), logger)
            answers.append(answer)
            return outputs

        outcome = self._replayed(request, engine, check)[0]
        if not outcome.succeeded or not answers:
            return outcome
        return replace(outcome, check=answers[-1])

    def _arguments(
        self,
        declaration: AssetDeclaration,
        asset: ProjectAsset,
        keys: tuple[str, ...],
        request: StepRequest,
        context: EngineContext,
    ) -> dict[str, Any]:
        """The function's arguments: its inputs, its context, the warehouse and its config."""
        arguments = self._inputs(asset.inputs, asset.all_partition_inputs, keys, request)
        parameters = declaration.signature.signature.parameters
        if "context" in parameters:
            arguments["context"] = context
        if "warehouse" in parameters:
            arguments["warehouse"] = self._warehouse
        arguments.update(self._config(declaration, asset.key, request.job))
        return arguments

    def _deliver(self, request: StepRequest, asset: ProjectAsset, call: _Calls) -> StepOutcome:
        """A destination's one call: never replayed and never continued, since it delivers to
        the outside from inside its function, once per attempt."""
        if request.carried is not None:
            raise StepRefused(f"{asset.key} is a destination; it runs in one invocation.")
        result = call(None)
        call.last.requested(returned_rows=False)
        assert isinstance(asset.declaration, AssetDeclaration)
        keys = tuple(request.step.keys)
        return StepOutcome(self._write(asset.declaration, asset, keys, result, request))

    def _replayed(
        self,
        request: StepRequest,
        engine: Mapping[str, Any],
        work: Callable[[], tuple[Output, ...]],
        *,
        keep: Callable[[], bool] = lambda: False,
    ) -> tuple[StepOutcome, Journal | None]:
        """Runs ``work`` (the function's call and its write) with the attempt's journal bound
        on this thread, and reads what the journal saw whatever ``work`` returned or raised.

        A leg the budget ended returns the journal's state to go on from, after pushing the
        expiry of the tables it still needs, whatever ``work`` raised while the leg's end
        unwound it, an ``s.NonRetryableError`` included: the end is the engine's, not a failure
        of the author's code, which runs again in the next leg and fails there if it raises
        then. Any other end finishes the journal: a failure (or
        the attempt's supersession) first stops the job it still runs (:meth:`_halt`), then its
        tables are dropped, and a replay that asked for another warehouse call, or returned
        without one the journal recorded, fails, not retried, even when the function caught the
        refusal.
        ``keep`` says the journal goes on beyond ``work``
        (an ingestion's first call, which returned rows): it is returned unfinished, and its
        tables wait for the end of that call.
        """
        journal = Journal(_attempt_key(request), engine.get("journal"), request.budget)
        failure: BaseException | None = None
        outputs: tuple[Output, ...] = ()
        try:
            with self._warehouse.journaled(journal):
                outputs = work()
            # ``work`` made the step's last call (a model's write follows its function): a call
            # the journal recorded and the replay did not make again ends it, not retried.
            journal.ensure_consumed()
        except LegEnded:
            pass
        except AttemptSuperseded:
            if not journal.leg_ended:
                self._halt(request, journal, report=False)
                self._warehouse.finish_journal(journal)
            raise
        except Exception as error:  # noqa: BLE001 - classified below, after the journal
            failure = error
        if journal.leg_ended and journal.failure is None:
            self._warehouse.extend_journal_tables(journal)
            continued = StepOutcome(
                continuation=Carried(engine={"journal": journal.state}),
                progress=_waiting(journal),
            )
            return continued, None
        if keep() and failure is None and journal.failure is None:
            return StepOutcome(outputs), journal
        self._finish(request, journal, failure)
        return StepOutcome(outputs), None

    def _finish(
        self, request: StepRequest, journal: Journal, failure: BaseException | None
    ) -> None:
        """Ends a replayed step's journal: after a failure, its running job stopped first; its
        tables dropped; then the failure raised, the journal's own where it met one.

        A failure that is not retried outranks one that is, as the journal ranks its own: the
        author's ``s.NonRetryableError`` outranks a retried failure the journal holds, which
        is logged with the step and stays its context where the author's error has none, and a
        refusal the journal holds outranks the author's error, which stays its cause; either
        way the step is not retried."""
        found = journal.failure
        if failure is not None or found is not None:
            self._halt(request, journal)
        try:
            self._warehouse.finish_journal(journal)
        except Exception:
            if (found is None or found.transient) and not isinstance(failure, NonRetryableError):
                raise
            # A failure that is not retried decides the outcome; the finish's own is logged.
            logging.getLogger(_LOGGER_NAME).exception(
                "Could not finish the journal of %s attempt %s", request.step.id, request.attempt
            )
        if found is not None:
            if type(failure) is type(found) and str(failure) == str(found):
                raise failure  # the journal's own refusal, its causes kept
            if isinstance(failure, NonRetryableError) and found.transient:
                # The author's error may carry a cause of its own, or suppress its context:
                # the failure it outranks is logged with the step, whatever its chain shows.
                logging.getLogger(f"{_LOGGER_NAME}.{request.run_id}.{request.step.id}").error(
                    "The journal of %s attempt %s held a failure the step's own error outranks",
                    request.step.id,
                    request.attempt,
                    exc_info=(type(found), found, found.__traceback__),
                )
                if failure.__cause__ is None and failure.__context__ is None:
                    failure.__context__ = found
                raise failure
            if failure is None:
                # The function swallowed it: raised as the journal holds it, with the retried
                # failure it outranked still in its chain.
                raise found
            raise found from failure
        if failure is not None:
            raise failure

    def _rows(
        self,
        request: StepRequest,
        asset: ProjectAsset,
        engine: Mapping[str, Any],
        call: _Calls,
        first: IngestionResource | None = None,
        first_journal: Journal | None = None,
    ) -> StepOutcome:
        """One leg of a row ingestion: its calls while the budget allows, then, once a call does
        not continue, its final phase.

        ``first`` is the attempt's first call, made already (its function was called as a
        replayed step's would be, since only its result says it returns rows), and
        ``first_journal`` the journal that call was made under, finished once its rows are
        staged.
        """
        address = self._address(asset.key)
        keys = tuple(request.step.keys)
        column = _partition_column(asset) if keys else None
        # The legs that staged into this attempt's table so far, this one included.
        legs = int(engine.get("legs") or 0) + 1
        try:
            leg = self._warehouse.ingestion_leg(
                address=address,
                key=_attempt_key(request),
                leg=legs,
                carried=engine.get("ingestion"),
                run_id=request.run_id,
                asset_key=asset.key,
                partition_column=column,
                partition_dates=None
                if column is None
                else tuple(date.fromisoformat(key) for key in keys),
            )
        except BaseException as error:
            if first is not None:
                first.close()
            if first_journal is not None:
                self._warehouse.finish_journal(first_journal)
            if "publish" in engine and not isinstance(error, LegEnded):
                # The final phase's job an earlier leg left running.
                self._halt(request, lambda: _carried_journal(request, engine, "publish"))
            raise
        state = {"legs": legs, "longest": float(engine.get("longest") or 0.0)}
        with leg:
            if "publish" not in engine:
                continued = self._pages(request, asset, call, leg, state, first, first_journal)
                if continued is not None:
                    return continued
            return self._publish_rows(request, address, engine, leg, state)

    def _pages(
        self,
        request: StepRequest,
        asset: ProjectAsset,
        call: _Calls,
        leg: IngestionLeg,
        state: dict[str, Any],
        first: IngestionResource | None,
        first_journal: Journal | None,
    ) -> StepOutcome | None:
        """The leg's calls, each staged: a continuation when the leg ends with more to fetch,
        None once a call did not continue.

        Another call starts only while the time the leg has used plus the longest call so far
        (``state["longest"]``, carried across legs) fits the leg's budget; the first call of a
        leg always runs. A call that asks for a delay before the next ends the leg whatever the
        budget, and the continuation carries the delay beside it.
        """
        budget = request.budget
        clock = time.monotonic if budget is None else budget.clock
        continuation = None if request.carried is None else request.carried.author
        resource = first
        while True:
            if resource is None:
                resource = _rows_of(asset.key, call(continuation))
            try:
                leg.stage(resource)
            finally:
                if first_journal is not None:
                    # The first call's own warehouse calls, if any, end with its rows.
                    self._warehouse.finish_journal(first_journal)
                    first_journal = None
            continuation = call.last.requested(returned_rows=True)
            after = call.last.after_seconds
            state["longest"] = max(state["longest"], clock() - call.started)
            resource = None
            if continuation is None:
                return None
            if after is not None or (budget is not None and not budget.fits(state["longest"])):
                carried = {"ingestion": leg.end_leg(), **state}
                return StepOutcome(
                    continuation=Carried(continuation, carried),
                    after_seconds=after,
                    progress=f"{leg.row_count:,} rows staged",
                )

    def _publish_rows(
        self,
        request: StepRequest,
        address: RelationAddress,
        engine: Mapping[str, Any],
        leg: IngestionLeg,
        state: dict[str, Any],
    ) -> StepOutcome:
        """The final phase, after the call that did not continue: its validations and its
        publish are calls of a journal of their own, which a later leg replays without calling
        the function."""
        publish = Journal(
            _publish_key(_attempt_key(request)), engine.get("publish"), request.budget
        )
        try:
            with self._warehouse.journaled(publish):
                ingested = leg.finish(
                    publishing=lambda: _publishing(request, address.qualified_name),
                    # Before the failed attempt drops its staging table, which the job reads;
                    # a superseded one reports nothing, as in a replayed step (see _halt).
                    failing=lambda error: self._halt(
                        request, publish, report=not isinstance(error, AttemptSuperseded)
                    ),
                )
        except LegEnded:
            carried = {"ingestion": leg.state, **state, "publish": publish.state}
            return StepOutcome(
                continuation=Carried(engine=carried),
                progress=f"{leg.row_count:,} rows staged; {_waiting(publish)}",
            )
        finally:
            if not publish.leg_ended:
                # It makes no tables of its own; finishing closes it.
                self._warehouse.finish_journal(publish)
        asset_key = request.step.asset
        return StepOutcome((Output(asset_key, address.qualified_name, ingested.row_count),))

    def _config(self, declaration: AssetDeclaration, key: str, job: str | None) -> dict[str, Any]:
        """The function's config argument: the job's values for this asset, else the defaults.

        A declaration admits a config only as the parameter named ``config``; its annotation
        cannot tell it apart, since ``s.WarehouseResource`` is a ``dg.Config`` too.
        """
        model = declaration.signature.config
        if model is None:
            return {}
        parameter = "config"
        value = self._project.job_configs.get(job or "", {}).get(key)
        try:
            if isinstance(value, model):
                return {parameter: value}
            if isinstance(value, Mapping):
                return {parameter: model.model_validate(dict(value))}
            return {parameter: model()}
        except Exception as error:  # noqa: BLE001 - pydantic reports in many ways
            raise StepRefused(f"{key}: config is invalid: {error}") from error

    def _check(
        self,
        request: StepRequest,
        asset: ProjectAsset,
        name: str,
        keys: tuple[str, ...],
        logger: logging.Logger,
    ) -> tuple[tuple[Output, ...], CheckResult]:
        """Runs the check and returns its answer: passed or not, the check ran and its step
        succeeds. One that raises, or returns anything but ``s.CheckResult``, fails its step."""
        check = next(
            (c for c in self._project.checks if c.asset == asset.key and c.name == name), None
        )
        if check is None:
            raise StepRefused(f"Check {name!r} of {asset.key} is not declared.")
        arguments = self._check_inputs(check, asset, keys, request)
        call = CallContinuation.for_call("check")
        parameters = check.declaration.signature.signature.parameters
        if "context" in parameters:
            arguments["context"] = EngineContext(
                request.run_id, asset.key, keys, logger, _call=call
            )
        if "warehouse" in parameters:
            arguments["warehouse"] = self._warehouse
        result = compute_adapter(check.declaration)(**arguments)
        call.requested(returned_rows=False)
        if not isinstance(result, dg.AssetCheckResult):
            raise WarehouseMaterializationError(f"Check {name} must return s.CheckResult.")
        return (Output(name, asset.key, _row_count(result.metadata)),), check_result(result)

    def _inputs(
        self,
        inputs: Mapping[str, str],
        all_partition_inputs: frozenset[str],
        keys: tuple[str, ...],
        request: StepRequest,
    ) -> dict[str, Any]:
        arguments: dict[str, Any] = {}
        for parameter, upstream_key in inputs.items():
            upstream = self._project.assets[upstream_key]
            whole = parameter in all_partition_inputs or upstream.calendar is None or not keys
            arguments[parameter] = self._load(upstream, None if whole else keys)
        return arguments

    def _check_inputs(
        self, check: ProjectCheck, asset: ProjectAsset, keys: tuple[str, ...], request: StepRequest
    ) -> dict[str, Any]:
        arguments: dict[str, Any] = {}
        for parameter in check.declaration.signature.inputs:
            target_key = check.inputs.get(parameter, asset.key)
            target = self._project.assets[target_key]
            arguments[parameter] = self._load(target, keys if target.calendar is not None else None)
        return arguments

    def _load(self, asset: ProjectAsset, keys: tuple[str, ...] | None) -> ir.Table:
        address = self._address(asset.key)
        if keys is None:
            return self._warehouse.table(name=address.name, namespace=address.namespace)
        column = _partition_column(asset)
        return self._warehouse.table_date_partitions(
            name=address.name,
            namespace=address.namespace,
            partition_column=column,
            partition_dates=tuple(date.fromisoformat(key) for key in keys),
        )

    def _write(
        self,
        declaration: AssetDeclaration,
        asset: ProjectAsset,
        keys: tuple[str, ...],
        result: object,
        request: StepRequest,
    ) -> tuple[Output, ...]:
        """Writes a destination's delivery or a returned table; row ingestions stage their
        calls' rows instead (see :meth:`_rows`)."""
        if declaration.concept == "destination":
            delivered = _delivery_metadata(result)
            # @legacy pipeline.get-secret: one without a connection names itself.
            sent_to = (
                asset.key
                if declaration.destination is None
                else f"connection:{declaration.destination}"
            )
            return (Output(asset.key, sent_to, delivered),)
        address = self._address(asset.key)
        dates = tuple(date.fromisoformat(key) for key in keys)
        column = _partition_column(asset) if keys else None
        table = result.value if isinstance(result, dg.Output) else result
        from segmentstream.connections._ga4_bigquery import Ga4QueryResult

        if isinstance(table, Ga4QueryResult):
            if (
                declaration.concept != "model"
                or table.asset_key != asset.key
                or not keys
                or table.partition_dates != keys
                or len(table.jobs) != 1
                or table.jobs[0].get("complete") is not True
                or not table.jobs[0].get("jobId")
            ):
                raise WarehouseMaterializationError("GA4 query result does not match this output.")
            # The broker has already atomically replaced the step's partitions.
            return (Output(asset.key, address.qualified_name, None),)
        if not isinstance(table, ir.Table):
            raise WarehouseMaterializationError(
                f"{asset.key} must return an Ibis table or ingestion rows."
            )

        # The warehouse enters the fence around its commit alone: a partition merge computes its
        # dates into staging first, so a wide fan-out holds its table's seats only to commit.
        def publishing() -> AbstractContextManager[_ThreadJobs | None]:
            return _publishing(request, address.qualified_name)

        if column is not None:
            self._warehouse.replace_date_partitions(
                address=address,
                expression=table,
                partition_column=column,
                partition_dates=dates,
                publishing=publishing,
            )
        else:
            self._warehouse.replace_table(
                address=address,
                expression=table,
                partition_column=_storage_column(declaration),
                publishing=publishing,
            )
        return (Output(asset.key, address.qualified_name, None),)

    def _address(self, key: str) -> RelationAddress:
        configuration = self._warehouse.configuration
        return relation_from_asset_key(
            dg.AssetKey(key.split("/")),
            catalog=configuration.catalog,
            default_namespace=configuration.default_namespace,
            namespace_prefix=configuration.namespace_prefix,
        )


class _Calls:
    """The calls of one step's function in one leg, each with the continuation it is handed.

    Every call gets a :class:`CallContinuation` of its own on the context, so
    ``context.continuation`` and ``context.continue_with`` answer for that call, and
    :attr:`started` says when the latest began on the leg's clock.
    """

    def __init__(
        self,
        runner: DefinitionsRunner,
        declaration: AssetDeclaration,
        context: EngineContext,
        arguments: Callable[[], dict[str, Any]],
        request: StepRequest,
    ) -> None:
        self._declaration = declaration
        self._context = context
        self._build = arguments
        self._arguments: dict[str, Any] | None = None
        self._invoke = compute_adapter(declaration)
        self._clock = time.monotonic if request.budget is None else request.budget.clock
        self.last = CallContinuation.for_call(declaration.concept)
        self.started = self._clock()

    def __call__(self, continuation: Any) -> object:
        self.last = CallContinuation.for_call(self._declaration.concept, continuation)
        self._context._call = self.last
        self.started = self._clock()
        if self._arguments is None:
            self._arguments = self._build()
        try:
            return self._invoke(**self._arguments)
        except NonRetryableError:
            raise  # the author's own, even when it is a TypeError too
        except TypeError as error:
            # Wrong arguments or a type the author's code cannot take: a code error, not a
            # transient one.
            raise StepRefused(f"{self._context.asset_key}: {error}") from error


def check_result(result: dg.AssetCheckResult) -> CheckResult:
    """A check's ``s.CheckResult`` as the engine keeps it (see :class:`CheckResult`).

    Each metadata value Dagster wrapped is unwrapped to its plain value: text, a number, a
    boolean, null, or a list or mapping of them. Any other value is handed on as it is, and the
    result keeps it as its text, or drops it when it has none; nothing here raises.
    """
    severity = getattr(result.severity, "value", result.severity)
    metadata = result.metadata if isinstance(result.metadata, Mapping) else {}
    return CheckResult(
        passed=bool(result.passed),
        severity=severity if isinstance(severity, str) else None,
        description=result.description,
        metadata={name: _plain(value) for name, value in metadata.items()},
    )


def _plain(value: object) -> object:
    """A metadata value as plain JSON where it is one, else the value it wraps."""
    try:
        if isinstance(value, dg.MetadataValue):
            value = value.value
        return _json_value(value, 0)
    except Exception:  # noqa: BLE001 - the result keeps its text, or drops it
        return value


#: How deep a metadata value's lists and mappings may nest before it is kept as its text.
_MAX_METADATA_DEPTH = 32


def _json_value(value: object, depth: int) -> object:
    if value is None or type(value) in (bool, str):
        return value
    if type(value) is int:
        return value
    if type(value) is float:
        if value != value or value in (float("inf"), float("-inf")):
            raise ValueError("not a JSON number")
        return float(value)
    if depth >= _MAX_METADATA_DEPTH:
        raise ValueError("nested too deeply")
    if type(value) is list or type(value) is tuple:
        assert isinstance(value, list | tuple)
        return [_json_value(item, depth + 1) for item in value]
    if type(value) is dict and all(isinstance(key, str) for key in value):
        assert isinstance(value, dict)
        return {key: _json_value(item, depth + 1) for key, item in value.items()}
    raise ValueError("not plain JSON")


def _rows_of(asset: str, result: object) -> IngestionResource:
    """A later call's rows; a call that returns a table once its ingestion returned rows is
    refused, since only rows continue."""
    if isinstance(result, IngestionResource):
        return result
    raise ContinuationRefused(
        f"{asset}: a call of an ingestion that continues returned a table; every call of a row "
        "ingestion returns rows."
    )


def _engine_state(request: StepRequest) -> Mapping[str, Any]:
    """This runner's own part of what the request carries; empty on an attempt's first leg."""
    engine = None if request.carried is None else request.carried.engine
    if engine is None:
        return {}
    if not isinstance(engine, Mapping):
        raise StepRefused("The carried engine state is not one this runner wrote.")
    return engine


def _attempt_key(request: StepRequest) -> str:
    """What names the attempt's journal, staging table and jobs: its run, step and number."""
    return f"{request.run_id}\0{request.step.id}\0{request.attempt}"


def _publish_key(key: str) -> str:
    """What names the journal of a row ingestion's final phase."""
    return f"{key}\0publish"


def _carried_journal(request: StepRequest, engine: Mapping[str, Any], part: str) -> Journal:
    """The journal an earlier leg carried as ``part``: a replayed step's (``journal``) or a row
    ingestion's final phase's (``publish``), bounded by this leg's budget."""
    key = _attempt_key(request)
    return Journal(_publish_key(key) if part == "publish" else key, engine[part], request.budget)


def _within_leg[**P, R](request: StepRequest, work: Callable[P, R]) -> Callable[P, R]:
    """``work`` with the leg's budget in force as its deadline, for a thread of its own."""

    def bounded(*args: P.args, **kwargs: P.kwargs) -> R:
        with _deadline.within(None if request.budget is None else request.budget.work()):
            return work(*args, **kwargs)

    return bounded


def _allowance(request: StepRequest) -> float:
    """The seconds the report that a cancelled commit ended may take: :data:`CLEANUP_SECONDS`,
    and never past what the leg's invocation affords before its outcome is recorded, even after
    a failure that came once the budget was spent."""
    work = request.budget.work() if request.budget is not None else _deadline.bounded()
    return work.ending(CLEANUP_SECONDS).remaining()


def _waiting(journal: Journal) -> str:
    """The progress phrase of a leg that ended waiting: the job's call and kind."""
    running = journal.running
    if running is None:
        return "waiting on an earlier attempt's commit job"
    return f"waiting on warehouse call {running.number} ({KINDS[running.kind]})"


class _ThreadJobs:
    """A publication's job protocol for the warehouse, called from the step's worker thread."""

    def __init__(self, publication: Publication) -> None:
        self._publication = publication

    def prior(self) -> tuple[tuple[str, str], ...]:
        return self._publication.prior

    def next_id(self, location: str) -> str:
        async def next_id() -> str:
            return await self._publication.next_id(location)

        with _fence_failures("register a commit job of"):
            return anyio.from_thread.run(next_id)

    def ended(self, job_id: str) -> None:
        try:
            anyio.from_thread.run_sync(self._publication.ended, job_id)
        except Exception:  # noqa: BLE001 - an end not heard keeps the seat; the commit's stands
            logging.getLogger(_LOGGER_NAME).exception(
                "Could not report commit job %s ended", job_id
            )


@contextmanager
def _fence_failures(what: str) -> Iterator[None]:
    """A fence that fails, other than by refusing, as the warehouse's transient failure.

    Its ledger was unreachable, say: the warehouse lets the error through unwrapped and the
    attempt fails retryably, as a runner crash does.
    """
    try:
        yield
    except (PublicationRefused, WarehouseMaterializationError):
        raise
    except Exception as error:
        raise PublicationUnavailable(f"Could not {what} the publication: {error}") from error


@contextmanager
def _publishing(request: StepRequest, target: str) -> Iterator[_ThreadJobs | None]:
    """The request's publish fence for ``target``, held from the step's worker thread around its
    final write."""
    publish = request.publish
    if publish is None:
        yield None
        return
    fence = publish(target)
    entered: list[Publication] = []

    async def enter() -> None:
        entered.append(await fence.__aenter__())

    async def leave(error: BaseException | None) -> None:
        await fence.__aexit__(
            type(error) if error else None, error, error.__traceback__ if error else None
        )

    # The fence lives on the event loop; this thread enters it, writes, then leaves it.
    with _fence_failures("enter"):
        anyio.from_thread.run(enter)
    try:
        yield _ThreadJobs(entered[0])
    except BaseException as error:
        try:
            anyio.from_thread.run(leave, error)
        except Exception:  # noqa: BLE001 - the commit's own failure is the step's
            logging.getLogger(_LOGGER_NAME).exception(
                "Could not leave the publication of %s", target
            )
        raise
    with _fence_failures("leave"):
        anyio.from_thread.run(leave, None)


def _partition_column(asset: ProjectAsset) -> str:
    declaration = asset.declaration
    choice = (
        declaration.options.partitioning
        if isinstance(declaration, AssetDeclaration)
        else declaration.partitioning
    )
    if not isinstance(choice, Partitioning.Daily):
        raise WarehouseMaterializationError(f"{asset.key} is not partitioned by date.")
    return choice.column


def _storage_column(declaration: AssetDeclaration) -> str | None:
    """The DATE column an unpartitioned asset's ``TableStorage`` keeps its whole-table
    replacement day-partitioned by, or None; only models declare one."""
    storage = declaration.options.storage
    return None if storage is None else storage.partition_by_date


def _destinations_allowed() -> bool:
    return os.environ.get(ALLOW_DESTINATIONS_ENV, "1") not in ("0", "false", "no")


def _delivery_metadata(result: object) -> int | None:
    metadata = getattr(result, "metadata", None)
    value = metadata.get("dagster/row_count") if isinstance(metadata, Mapping) else None
    return _int(getattr(value, "value", value))


def _row_count(metadata: Mapping[str, Any] | None) -> int | None:
    if not metadata:
        return None
    for name in ("rows", "row_count", "dagster/row_count"):
        if name in metadata:
            return _int(getattr(metadata[name], "value", metadata[name]))
    return None


#: The largest row count an output records: a signed 64-bit integer, what every reader holds.
_MAX_ROWS = 2**63 - 1


def _int(value: object) -> int | None:
    """A row count an output can record: a non-negative integer that fits 64 bits, else none.

    A count the author's metadata gives may be any integer, and one too long to write as text
    would make the step's success event fail to serialize, so its success would never be
    recorded."""
    return value if type(value) is int and 0 <= value <= _MAX_ROWS else None


class _TailBuffer(io.TextIOBase):
    """A text sink that keeps the last ``limit`` lines."""

    def __init__(self, limit: int) -> None:
        super().__init__()
        self._limit = limit
        self._lines: list[str] = []
        self._partial = ""

    def write(self, text: str) -> int:
        self._partial += text
        *complete, self._partial = self._partial.split("\n")
        self._lines.extend(complete)
        if len(self._lines) > self._limit:
            del self._lines[: len(self._lines) - self._limit]
        return len(text)

    def writable(self) -> bool:
        return True

    def lines(self) -> tuple[str, ...]:
        lines = [*self._lines, *([self._partial] if self._partial else [])]
        return tuple(lines[-self._limit :])


__all__ = [
    "ALLOW_DESTINATIONS_ENV",
    "DefinitionsRunner",
    "EngineContext",
    "StepLog",
    "StepRefused",
]

_ = Sequence
