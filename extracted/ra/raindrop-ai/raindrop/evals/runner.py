"""One replay protocol for local callbacks, hosted judges and saved UI runs."""

from __future__ import annotations

import asyncio
import time
from typing import Any
from urllib.parse import quote, urlencode
from uuid import uuid4

from pydantic import TypeAdapter, ValidationError

from .agents import AgentExecution, invoke, prepare_agent_input
from .capture import capture_row, record_output, upload_capture
from .client import EvalAPIError, EvalClient, replay_ingest_endpoint
from .datasets import (
    read_dataset,
    reference_column,
    replay_row,
    resolve_suite_evaluators,
)
from .models import (
    MAX_REPETITIONS,
    AgentEndpoint,
    Dataset,
    Destination,
    EvalProgram,
    EvalSuite,
    Evaluator,
    LocalEvaluator,
    LocalEvaluatorContext,
    ReferenceOutput,
    RepetitionSettings,
    Repetitions,
    RowResult,
    Selection,
    SuiteResult,
    SuiteRunVerdict,
    assess_verdict,
    count_agent_errors,
    evaluator_name,
    grader_summary,
    parse_verdict,
    suite_verdict_config,
    summarize_repetitions,
)
from .trace_tools import without_case_context


def select_rows(
    dataset: Dataset, row_ids: list[str] | None = None
) -> list[str]:
    ids = row_ids if row_ids is not None else [r.id for r in dataset.rows]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError("Selected rows must be nonempty and unique")
    available = {r.id for r in dataset.rows}
    if set(ids) - available:
        raise ValueError("Selection contains an unknown row")
    return [r.id for r in dataset.rows if r.id in ids]


_REPETITIONS = TypeAdapter(Repetitions)


def row_repetitions(
    row_ids: list[str], repetitions: Repetitions | dict[str, Any] | None
) -> dict[str, int]:
    """Per-row counts for the selected rows that run more than once."""
    if repetitions is None:
        return {}
    try:
        settings = _REPETITIONS.validate_python(repetitions)
    except ValidationError:
        raise ValueError(
            f"Repetitions must be an integer from 1 to {MAX_REPETITIONS}"
        ) from None
    if not isinstance(settings, RepetitionSettings):
        settings = RepetitionSettings(default=settings)
    unknown = next((row for row in settings.rows if row not in set(row_ids)), None)
    if unknown is not None:
        raise ValueError(f"Repetitions name a row that is not selected: {unknown}")
    counts = {
        row: settings.rows.get(row, settings.default or 1) for row in row_ids
    }
    return {row: count for row, count in counts.items() if count > 1}


def selected_repetitions(
    repetitions: Repetitions | dict[str, Any] | None, row_ids: list[str]
) -> Repetitions | dict[str, Any] | None:
    """A session covers part of a suite, so per-row counts for rows outside it do not apply."""
    if isinstance(repetitions, RepetitionSettings):
        repetitions = repetitions.model_dump(exclude_none=True)
    if not isinstance(repetitions, dict) or not isinstance(repetitions.get("rows"), dict):
        return repetitions
    selected = set(row_ids)
    return {
        **repetitions,
        "rows": {
            row: count for row, count in repetitions["rows"].items() if row in selected
        },
    }


def run_key(row_id: str, repetition: int) -> str:
    """The key the server stores a run under: the row id, then `<row id>#<n>`."""
    return row_id if repetition == 0 else f"{row_id}#{repetition}"


def queued_plan(detail: dict[str, Any]) -> tuple[list[str], dict[str, int]]:
    """The dataset rows of a queued run, in plan order, and how often each runs."""
    runs: dict[str, set[str]] = {}
    for row in detail["rows"]:
        runs.setdefault(row.get("dataset_row_id") or row["row_id"], set()).add(
            row["row_id"]
        )
    return list(runs), {row: len(keys) for row, keys in runs.items() if len(keys) > 1}


async def read_details(
    client: EvalClient, run_id: str, **options: Any
) -> dict[str, Any]:
    result = await client.request(
        "GET", f"/v1/replays/{quote(run_id, safe='')}", **options
    )
    if result["replay"]["id"] != run_id:
        raise ValueError("Raindrop returned a different run")
    return result


async def read_eval_run(
    client: EvalClient, run_id: str, *, query_url: str | None = None
) -> dict[str, Any]:
    detail = await read_details(client, run_id, query_url=query_url)
    if len(detail["eval_runs"]) >= 200:
        raise ValueError("Run evaluation history exceeds the read limit")
    evaluators = []
    for entry in detail["eval_runs"]:
        data = await read_evaluation(client, entry["id"], query_url=query_url)
        evaluators.append(
            {
                **data,
                "evaluator": data["evalSlug"],
                "evaluatorId": entry["eval_id"],
                "programVersion": entry["program_version"],
                "executedBy": entry["executed_by"],
            }
        )
    replay = detail["replay"]
    return {
        "runId": replay["id"],
        "datasetId": replay["dataset_id"],
        "datasetVersionId": replay["dataset_version_id"],
        "status": replay["status"],
        "counts": replay["counts"],
        "tracesExpireAt": replay["traces_expire_at"],
        "tracesExpired": replay["traces_expired"],
        "evaluators": evaluators,
        "rows": [
            {
                "rowId": r["row_id"],
                "datasetRowId": r.get("dataset_row_id") or r["row_id"],
                "repetition": r.get("repetition", 0),
                "attempt": r["attempt"],
                "status": r["status"],
                "traceId": r["trace_id"],
                "error": r["error"],
            }
            for r in detail["rows"]
        ],
    }


def _with_graders(result: dict[str, Any]) -> dict[str, Any]:
    result["graders"] = [grader_summary(entry) for entry in result.pop("evaluators")]
    return result


async def read_eval_set_run(
    client: EvalClient, run_id: str, *, query_url: str | None = None
) -> dict[str, Any]:
    """Read the scenarios and graders from an existing run."""
    return _with_graders(await read_eval_run(client, run_id, query_url=query_url))


async def read_evaluation(
    client: EvalClient, run_id: str, **options: Any
) -> dict[str, Any]:
    data = (
        await client.request(
            "GET",
            f"/v1/eval-runs/{quote(run_id, safe='')}?include=traces",
            retries=2,
            **options,
        )
    )["data"]
    if data["id"] != run_id:
        raise ValueError("Raindrop returned a different evaluation")
    return data


async def evaluate_eval_run(
    client: EvalClient,
    run_id: str,
    *,
    evaluators: list[str],
    evaluator_pins: dict[str, dict[str, Any]] | None = None,
    wait_ms: float = 600000,
    poll_interval_ms: float = 2000,
    query_url: str | None = None,
    trace_evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if (
        not evaluators
        or len(set(evaluators)) != len(evaluators)
        or any(not e.strip() for e in evaluators)
    ):
        raise ValueError("Evaluator references must be nonempty and unique")
    if wait_ms < 0 or poll_interval_ms <= 0:
        raise ValueError("Invalid evaluator polling settings")
    pins = evaluator_pins or {}
    if set(pins) - set(evaluators):
        raise ValueError("Evaluator pins contain an unselected evaluator")
    starts = []
    causes = []
    for slug in evaluators:
        body = {"source": {"replay": run_id}, **pins.get(slug, {})}
        if trace_evidence is not None:
            body["source"]["traceEvidence"] = trace_evidence
        try:
            data = (
                await client.request(
                    "POST",
                    f"/v1/evals/{quote(slug, safe='')}/runs",
                    body=body,
                    query_url=query_url,
                )
            )["data"]
            pin = pins.get(slug)
            if pin and (
                data.get("evalId") != pin["expectedEvalId"]
                or data.get("programVersion") != pin["expectedProgramVersion"]
            ):
                raise ValueError("Hosted evaluator did not honor its version pin")
            starts.append((slug, data))
        except Exception as error:
            causes.append(error)
    if causes:
        error = RuntimeError("Could not start every evaluator")
        error.started_runs, error.causes = starts, causes
        raise error
    return {
        "runId": run_id,
        "evaluators": await wait_for_eval_runs(
            client,
            starts,
            wait_ms=wait_ms,
            poll_interval_ms=poll_interval_ms,
            query_url=query_url,
        ),
    }


async def grade_eval_run(
    client: EvalClient,
    run_id: str,
    *,
    graders: list[str],
    grader_pins: dict[str, dict[str, Any]] | None = None,
    wait_ms: float = 600000,
    poll_interval_ms: float = 2000,
    query_url: str | None = None,
    trace_evidence: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Apply hosted graders to a run without replaying the agent."""
    pins = {}
    for slug, pin in (grader_pins or {}).items():
        wire_pin = dict(pin)
        if "expectedGraderId" in wire_pin:
            if "expectedEvalId" in wire_pin:
                raise ValueError("Supply only one expected grader id")
            wire_pin["expectedEvalId"] = wire_pin.pop("expectedGraderId")
        pins[slug] = wire_pin
    result = await evaluate_eval_run(
        client,
        run_id,
        evaluators=graders,
        evaluator_pins=pins,
        wait_ms=wait_ms,
        poll_interval_ms=poll_interval_ms,
        query_url=query_url,
        trace_evidence=trace_evidence,
    )
    return _with_graders(result)


async def wait_for_eval_runs(
    client: EvalClient,
    starts: list[tuple[str, dict[str, Any]]],
    *,
    wait_ms: float,
    poll_interval_ms: float,
    query_url: str | None = None,
) -> list[dict[str, Any]]:
    """Poll started hosted eval runs, keyed by evaluator slug, until each has finished."""
    deadline = time.monotonic() + wait_ms / 1000

    async def wait(slug: str, start: dict[str, Any]) -> dict[str, Any]:
        while True:
            data = await read_evaluation(
                client, start["runId"], query_url=query_url, deadline=deadline
            )
            if data["status"] != "running":
                if data["evalSlug"] != slug:
                    raise ValueError("Hosted evaluator returned the wrong slug")
                return {
                    "evaluator": slug,
                    "runId": data["id"],
                    "status": data["status"],
                    "url": start.get("url"),
                    "summary": data["summary"],
                    "error": data["error"],
                    "outcomes": data["traces"],
                }
            if time.monotonic() >= deadline:
                raise TimeoutError(
                    f"Evaluator {slug} did not finish within {wait_ms}ms"
                )
            await asyncio.sleep(
                min(poll_interval_ms / 1000, max(0, deadline - time.monotonic()))
            )

    return list(await asyncio.gather(*(wait(slug, start) for slug, start in starts)))


class EvalSuiteRunSession:
    def __init__(
        self,
        client: EvalClient,
        suite: EvalSuite,
        dataset: Dataset,
        row_ids: list[str],
        destination: Destination,
        *,
        parameters: dict[str, Any] | None = None,
        run_id: str | None = None,
        repetitions: dict[str, int] | None = None,
        baseline: str | None = None,
        agent_endpoint: AgentEndpoint | None = None,
    ) -> None:
        self.client, self.suite, self.dataset, self.row_ids, self.destination = (
            client,
            suite,
            dataset,
            row_ids,
            destination,
        )
        self.repetitions = dict(repetitions or {})
        # One key per planned run, grouped by dataset row. A row that runs once is keyed by its id.
        self.run_keys = {
            row: [run_key(row, n) for n in range(self.repetitions.get(row, 1))]
            for row in row_ids
        }
        self.runs = {
            key: (row, n) for row, keys in self.run_keys.items() for n, key in enumerate(keys)
        }
        self.id = str(uuid4())
        self.queued_run_id = run_id
        self.agent_endpoint = agent_endpoint
        # A queued run was planned elsewhere, criteria included; claiming it sends none.
        self.verdict_config = (
            None
            if run_id
            else suite_verdict_config(
                suite, baseline if baseline is not None else suite.baseline
            )
        )
        # Set when Raindrop started the hosted eval runs with the replay; they are only awaited.
        self.hosted_runs: list[tuple[str, dict[str, Any]]] | None = None
        self.execution: AgentExecution | None = (
            suite.agent.start(parameters or {})
            if suite.agent and agent_endpoint is None
            else None
        )
        self.ready: asyncio.Task[None] | None = None
        self.finishing: asyncio.Task[SuiteResult] | None = None
        self.active: set[asyncio.Future[None]] = set()
        self.permits = asyncio.Semaphore(suite.concurrency)
        self.attempts: set[tuple[str, int]] = set()
        self.completed: list[RowResult] = []
        self.parents: dict[str, dict[str, Any]] = {}
        self.evidence: dict[tuple[str, int], dict[str, Any]] = {}
        self.plan: dict[str, Any] = {}
        self.ingest_url = ""
        self.dataset_rows = {row.id: row for row in dataset.rows}
        self.references = {
            row_id: column
            for row_id in row_ids
            if (row := self.dataset_rows.get(row_id)) is not None
            and (column := reference_column(dataset.dataset.columns, row)) is not None
            and row.values.get(column.name) is not None
        }

    @property
    def eval_set(self) -> EvalSuite:
        return self.suite

    @property
    def scenario_ids(self) -> list[str]:
        return self.row_ids

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        return await self.client.request(
            method, path, query_url=self.destination.query_url, **kwargs
        )

    async def _report(self, body: dict[str, Any]) -> Any:
        return await self._request(
            "POST", f"/v1/replays/{self.id}/report", body=body, retries=2
        )

    async def _prepare(self) -> None:
        if self.dataset.dataset.version_id is None:
            raise ValueError("Dataset has no version yet")
        for entry in self.suite.evaluators:
            evaluator = entry.evaluator
            if isinstance(evaluator, LocalEvaluator) and evaluator.requires_reference:
                if len(self.references) != len(self.row_ids):
                    raise ValueError(
                        f"Evaluator {evaluator.slug} requires a reference answer "
                        "or recorded reference trace before replay"
                    )
        if self.queued_run_id is None and any(
            not isinstance(entry.evaluator, LocalEvaluator)
            for entry in self.suite.evaluators
        ):
            await self._start_suite_execution()
            if self.agent_endpoint is not None:
                self.id = self.queued_run_id
                return
        git_fields = await self.client.git_fields()
        if self.queued_run_id:
            detail = await read_details(
                self.client, self.queued_run_id, query_url=self.destination.query_url
            )
            if detail["replay"]["status"] != "queued":
                raise ValueError("Run is already claimed or finished")
            if detail["replay"]["dataset_id"] != str(self.dataset.dataset.id) or detail[
                "replay"
            ]["dataset_version_id"] != str(self.dataset.dataset.version_id):
                raise ValueError("Queued run uses a different dataset version")
            self.plan = await self._request(
                "POST", f"/v1/replays/{self.queued_run_id}/claim", body=git_fields
            )
            self.id = self.queued_run_id
        else:
            self.plan = await self._request(
                "POST",
                "/v1/replays",
                body={
                    "dataset_slug": self.dataset.dataset.slug,
                    "dataset_version_id": str(self.dataset.dataset.version_id),
                    "request_key": self.id,
                    "row_ids": self.row_ids,
                    **({"repetitions": self.repetitions} if self.repetitions else {}),
                    **(
                        {"verdict_config": self.verdict_config}
                        if self.verdict_config is not None
                        else {}
                    ),
                    **git_fields,
                },
                retries=2,
            )
            self.id = self.plan["replay"]["id"]
        # Each dataset row is planned once, with its later runs listed under it.
        planned = [
            (run["row_id"], row["row_id"], run.get("repetition", 0))
            for row in self.plan["rows"]
            for run in [{**row, "repetition": 0}, *row.get("repetitions", [])]
        ]
        if self.plan["replay"]["id"] != self.id or planned != [
            (key, *run) for key, run in self.runs.items()
        ]:
            raise ValueError("Replay plan does not match selected rows")
        if not self.plan["ingest_url"]:
            raise ValueError("Run is already claimed")
        self.ingest_url = replay_ingest_endpoint(
            self.plan["ingest_url"],
            self.destination.replay_ingest_url or self.client.replay_ingest_url,
        )
        await self._report({"type": "started", **git_fields})
        for entry in self.suite.evaluators:
            evaluator = entry.evaluator
            if not isinstance(evaluator, LocalEvaluator):
                continue
            registered = (
                await self._request(
                    "PUT",
                    f"/v1/evals/{evaluator.slug}/local",
                    body={"name": evaluator.name, "output": evaluator.output},
                )
            )["data"]
            if (
                registered["slug"] != evaluator.slug
                or registered["output"] != evaluator.output
            ):
                raise ValueError(
                    "Local evaluator registration returned a different identity"
                )
            run_id = str(uuid4())
            started = (
                await self._request(
                    "POST",
                    f"/v1/evals/{evaluator.slug}/runs/local",
                    body={
                        "type": "started",
                        "runId": run_id,
                        "expectedEvalId": registered["id"],
                        "expectedProgramVersion": registered["programVersion"],
                        "source": {"replay": self.id},
                    },
                    retries=2,
                )
            )["data"]
            if started["id"] != run_id:
                raise ValueError("Local evaluator returned the wrong run id")
            self.parents[evaluator.slug] = started

    def _hosted(self) -> list[Evaluator]:
        return [
            entry
            for entry in self.suite.evaluators
            if not isinstance(entry.evaluator, LocalEvaluator)
        ]

    async def _start_suite_execution(self) -> None:
        """Raindrop creates a queued replay and starts the hosted eval runs that grade it.

        Each row is graded as soon as its trace settles, while later rows still run.
        """
        hosted = self._hosted()
        slugs = [evaluator_name(entry) for entry in hosted]
        body: dict[str, Any] = {
            "datasetId": str(self.dataset.dataset.id),
            "datasetVersionId": str(self.dataset.dataset.version_id),
            "rowIds": self.row_ids,
            "evaluators": slugs,
            "requestKey": self.id,
        }
        if self.repetitions:
            body["repetitions"] = self.repetitions
        if self.verdict_config is not None:
            body["verdictConfig"] = self.verdict_config
        if self.agent_endpoint is not None:
            body["agent"] = self.agent_endpoint.wire()
        pins = hosted_pins(hosted)
        if pins:
            body["evaluatorPins"] = pins
        data = (
            await self._request(
                "POST", "/v1/evals/executions/suite", body=body, retries=2
            )
        )["data"]
        started = {run["evaluator"]: run for run in data["evaluators"]}
        if len(started) != len(data["evaluators"]) or set(started) != set(slugs):
            raise ValueError("Raindrop started a different set of evaluators")
        for slug, pin in pins.items():
            if started[slug]["evalId"] != pin["expectedEvalId"]:
                raise ValueError("Hosted evaluator did not honor its version pin")
        self.hosted_runs = [(slug, started[slug]) for slug in slugs]
        self.queued_run_id = data["replayId"]

    async def _ensure_ready(self) -> None:
        if self.ready is None:
            self.ready = asyncio.create_task(self._prepare())
        await asyncio.shield(self.ready)

    async def run(
        self, *, selection: Selection | dict[str, Any], attempt: int = 0
    ) -> SuiteResult:
        if self.finishing is not None:
            raise RuntimeError("Run is already finishing")
        selected = (
            selection
            if isinstance(selection, Selection)
            else Selection.model_validate(selection)
        )
        if (
            selected.dataset.dataset.id != self.dataset.dataset.id
            or selected.dataset.dataset.version_id != self.dataset.dataset.version_id
        ):
            raise ValueError("Selected dataset version does not match the run")
        if len(selected.row_ids) != 1 or selected.row_ids[0] not in self.row_ids:
            raise ValueError("Row-scoped execution requires exactly one planned row")
        if isinstance(attempt, bool) or not isinstance(attempt, int) or attempt < 0:
            raise ValueError("Attempt must be a nonnegative integer")
        key = (selected.row_ids[0], attempt)
        if key in self.attempts:
            raise ValueError("This row attempt already ran")
        self.attempts.add(key)
        completion = asyncio.get_running_loop().create_future()
        self.active.add(completion)

        async def run_one(planned_run: str) -> RowResult:
            await self._ensure_ready()
            result = await self._run_row(planned_run, attempt)
            self.completed.append(result)
            return result

        try:
            # Every planned repetition of the row runs, and all settle before a failure is
            # reported, so `finish` never closes the replay under a run still in flight.
            outcomes = await asyncio.gather(
                *(run_one(planned_run) for planned_run in self.run_keys[key[0]]),
                return_exceptions=True,
            )
            failure = next(
                (item for item in outcomes if isinstance(item, BaseException)), None
            )
            if failure is not None:
                raise failure
            return self._result(
                "running",
                outcomes,
                {
                    "total": len(outcomes),
                    "pending": 0,
                    "done": sum(row.status == "done" for row in outcomes),
                    "missing": sum(row.status == "missing" for row in outcomes),
                },
                list(
                    {
                        verdict.evaluator: {
                            "evaluator": verdict.evaluator,
                            "runId": verdict.verdict.get("runId"),
                            "status": "completed",
                            "url": verdict.verdict.get("url"),
                            "summary": None,
                            "error": None,
                        }
                        for row in outcomes
                        for verdict in row.verdicts
                    }.values()
                ),
            )
        finally:
            self.active.discard(completion)
            if not completion.done():
                completion.set_result(None)

    async def run_selected(self, *, attempt: int = 0) -> SuiteResult:
        """Always finalize claimed work, including failed and cancelled callbacks."""
        failure = None
        try:
            outcomes = await asyncio.gather(
                *(
                    self.run(
                        selection=Selection(dataset=self.dataset, row_ids=[row]),
                        attempt=attempt,
                    )
                    for row in self.row_ids
                ),
                return_exceptions=True,
            )
            failure = next(
                (item for item in outcomes if isinstance(item, BaseException)), None
            )
        except BaseException as error:
            failure = error
        try:
            result = await self.finish()
        except BaseException:
            if failure is not None:
                raise failure
            raise
        if failure is not None:
            raise failure
        return result

    async def _run_row(self, row_id: str, attempt: int) -> RowResult:
        """Runs one planned run. `row_id` is the run's key; retries stay inside it."""
        dataset_row_id, repetition = self.runs[row_id]
        columns = self.dataset.dataset.columns
        # Built afresh for every run, so an agent that mutates its input cannot change
        # what a later repetition or retry is given.
        row = replay_row(columns, self.dataset_rows[dataset_row_id])
        reported = {
            **row.model_dump(),
            "id": row_id,
            "dataset_row_id": dataset_row_id,
            "repetition": repetition,
        }
        correlation = next(
            run["correlation_id"]
            for planned in self.plan["rows"]
            for run in [planned, *planned.get("repetitions", [])]
            if run["row_id"] == row_id
        )
        if attempt:
            receipt = await self._report(
                {
                    "type": "attempt_started",
                    "row_id": row_id,
                    "attempt": attempt,
                    "request_key": str(uuid4()),
                }
            )
            if (
                receipt["row"]["row_id"] != row_id
                or receipt["row"]["attempt"] != attempt
            ):
                raise ValueError("Retry receipt does not match the row attempt")
            correlation = receipt["row"]["correlation_id"]
        capture = None
        failure = None
        # `concurrency` limits agent calls only: the permit is released before this run's
        # trace wait and grading, so they overlap with later rows' agent calls.
        async with self.permits:
            try:
                agent_input = await prepare_agent_input(
                    row, self.execution.agent.to_input if self.execution else None
                )
                with capture_row(
                    correlation,
                    agent_input,
                    attributes=dict(self.client.app_git_snapshot.properties),
                ) as capture:
                    result = (
                        await self.execution.run(agent_input)
                        if self.execution
                        else await invoke(
                            self.suite.run, agent_input, wait_on_cancel=True
                        )
                    )
                    record_output(result)
            except Exception as error:
                failure = str(error) or type(error).__name__
        evidence = None
        try:
            if capture:
                evidence = {
                    "rowId": row_id,
                    **await upload_capture(
                        self.client, capture, self.id, self.ingest_url
                    ),
                }
            if evidence:
                self.evidence[(row_id, attempt)] = evidence
            if not evidence:
                raise RuntimeError("No replay trace captured")
            if not failure:
                pair = await self._read_pair(row_id, attempt, evidence)
        except Exception as error:
            failure = failure or str(error)
        if failure:
            await self._report(
                {
                    "type": "row_missing",
                    "row_id": row_id,
                    "attempt": attempt,
                    "error": failure,
                }
            )
            return RowResult(
                **reported,
                attempt=attempt,
                status="missing",
                error=failure,
                trace_id=evidence["traceId"] if evidence else None,
            )
        verdicts = []
        for entry in self.suite.evaluators:
            evaluator = entry.evaluator
            if not isinstance(evaluator, LocalEvaluator):
                continue
            parent = self.parents[evaluator.slug]
            started = time.monotonic()
            try:
                reference = pair.get("referenceOutput")
                resolved_reference = None
                if reference is not None:
                    resolved_reference = ReferenceOutput.model_validate(reference)
                    if resolved_reference.trace is not None:
                        resolved_reference.trace = without_case_context(resolved_reference.trace)
                if evaluator.requires_reference and resolved_reference is None:
                    raise ValueError(
                        f"Evaluator {evaluator.slug} requires a reference output, "
                        "but none was found for this row"
                    )
                verdict = parse_verdict(
                    evaluator.output,
                    await invoke(
                        evaluator.judge,
                        LocalEvaluatorContext(
                            trace=without_case_context(pair["candidate"]["trace"]),
                            reference_output=resolved_reference,
                            row_metadata=pair.get("rowMetadata", {}),
                        ),
                    ),
                )
            except Exception as error:
                verdict = {"error": (str(error) or type(error).__name__)[:600]}
            request_id = str(uuid4())
            data = (
                await self._request(
                    "POST",
                    f"/v1/evals/{evaluator.slug}/runs/local",
                    body={
                        "type": "attempt",
                        "runId": parent["id"],
                        "requestId": request_id,
                        "source": {
                            "replay": self.id,
                            "rowId": row_id,
                            "attempt": attempt,
                            "traceEvidence": [evidence],
                        },
                        "verdict": verdict,
                        "durationMs": int((time.monotonic() - started) * 1000),
                    },
                    retries=2,
                )
            )["data"]
            if (
                data["runId"],
                data["requestId"],
                data["rowId"],
                data["attempt"],
                data["traceId"],
            ) != (parent["id"], request_id, row_id, attempt, evidence["traceId"]):
                raise ValueError(
                    "Local evaluator returned a mismatched attempt receipt"
                )
            wire = {
                "evaluator": evaluator.slug,
                "runId": parent["id"],
                "url": parent["url"],
                **data["outcome"],
            }
            verdicts.append(assess_verdict(entry, wire, evaluator.output))
        return RowResult(
            **reported,
            attempt=attempt,
            status="done",
            trace_id=evidence["traceId"],
            verdicts=verdicts,
        )

    async def _read_pair(
        self, row_id: str, attempt: int, evidence: dict[str, Any]
    ) -> dict[str, Any]:
        deadline = time.monotonic() + self.suite.trace_wait_ms / 1000
        query = urlencode(
            [
                ("row_id", row_id),
                ("attempt", str(attempt)),
                ("expected_trace_id", evidence["traceId"]),
            ]
            + [("expected_span_id", span) for span in evidence["spanIds"]]
        )
        while True:
            pair = await self._request(
                "GET",
                f"/v1/replays/{self.id}/trace?{query}",
                retries=2,
                deadline=deadline,
            )
            if pair["state"] == "ready":
                if (
                    # The 1.x-facing replay route still returns this key.
                    pair["caseId"],
                    pair["attempt"],
                    pair["datasetVersion"]["id"],
                ) != (
                    row_id,
                    attempt,
                    str(self.dataset.dataset.version_id),
                ):
                    raise ValueError(
                        "Trace pair belongs to a different row, attempt or dataset version"
                    )
                if pair["candidate"]["trace"]["event"]["id"] != evidence["traceId"]:
                    raise ValueError("Trace pair returned a different trace")
                return pair
            if pair["state"] != "pending" or time.monotonic() >= deadline:
                raise RuntimeError(f"Trace pair unavailable: {pair['state']}")
            await asyncio.sleep(min(0.5, max(0, deadline - time.monotonic())))

    def _result(
        self,
        status: str,
        rows: list[RowResult],
        counts: dict[str, Any],
        evaluators: list[dict[str, Any]],
        **kwargs: Any,
    ) -> SuiteResult:
        # A retried run counts once, by its latest attempt, as it does for `passed`.
        latest = list(
            {row.id: row for row in sorted(rows, key=lambda row: row.attempt)}.values()
        )
        return SuiteResult(
            run_id=self.id,
            name=self.suite.name,
            status=status,
            rows=rows,
            counts=counts,
            evaluators=evaluators,
            traces_expired=kwargs.get("traces_expired", False),
            traces_expire_at=kwargs.get("traces_expire_at"),
            **(
                {
                    "repetitions": summarize_repetitions(latest),
                    "agent_errors": count_agent_errors(latest),
                }
                if any(row.repetition for row in rows)
                else {}
            ),
        )

    async def finish(self) -> SuiteResult:
        if self.finishing is None:
            self.finishing = asyncio.create_task(self._finish())
        return await asyncio.shield(self.finishing)

    async def _finish_local(self) -> list[dict[str, Any]]:
        summaries = []
        failure = None
        for slug, parent in self.parents.items():
            try:
                data = (
                    await self._request(
                        "POST",
                        f"/v1/evals/{slug}/runs/local",
                        body={
                            "type": "finished",
                            "runId": parent["id"],
                            "source": {"replay": self.id},
                        },
                        retries=2,
                    )
                )["data"]
                if data["id"] != parent["id"]:
                    raise ValueError(
                        "Local evaluator finalization returned a different run"
                    )
                summaries.append(
                    {
                        "evaluator": slug,
                        "runId": data["id"],
                        "status": data["status"],
                        "url": data["url"],
                        "summary": data["summary"],
                        "error": data["error"],
                    }
                )
            except Exception as error:
                if failure is None:
                    failure = error
        if failure is not None:
            raise failure
        return summaries

    async def _wait_for_endpoint_rows(self) -> list[RowResult]:
        """Raindrop runs the rows on the agent endpoint; wait for the replay to end."""
        wait_ms = self.suite.eval_wait_ms
        deadline = time.monotonic() + wait_ms / 1000
        while True:
            detail = await read_details(
                self.client,
                self.id,
                query_url=self.destination.query_url,
                retries=2,
                deadline=deadline,
            )
            if detail["replay"]["status"] in ("complete", "failed"):
                break
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Run {self.id} did not finish within {wait_ms}ms")
            await asyncio.sleep(
                min(
                    self.suite.eval_poll_interval_ms / 1000,
                    max(0, deadline - time.monotonic()),
                )
            )
        rows = []
        for run in detail["rows"]:
            if run["row_id"] not in self.runs:
                raise ValueError("Replay rows do not match the selected rows")
            dataset_row_id, repetition = self.runs[run["row_id"]]
            row = replay_row(
                self.dataset.dataset.columns, self.dataset_rows[dataset_row_id]
            )
            rows.append(
                RowResult(
                    **{
                        **row.model_dump(),
                        "id": run["row_id"],
                        "dataset_row_id": dataset_row_id,
                        "repetition": repetition,
                    },
                    attempt=run["attempt"],
                    status=run["status"],
                    trace_id=run["trace_id"],
                    error=run["error"],
                )
            )
        return rows

    async def _read_verdict(self) -> SuiteRunVerdict | None:
        """Poll the run's verdict until Raindrop has decided it, or the wait runs out.

        A claimed queued run may have been planned without criteria; it then has no verdict.
        """
        deadline = time.monotonic() + self.suite.eval_wait_ms / 1000
        while True:
            try:
                data = await self._request(
                    "GET", f"/v1/replays/{self.id}/verdict", retries=2, deadline=deadline
                )
            except EvalAPIError as error:
                if error.status == 404:
                    if self.verdict_config is None:
                        return None
                    raise RuntimeError(
                        "Raindrop stored no pass/fail criteria for this run"
                    ) from error
                raise
            verdict = SuiteRunVerdict.model_validate(data)
            if verdict.status != "pending" or time.monotonic() >= deadline:
                return verdict
            await asyncio.sleep(
                min(
                    self.suite.eval_poll_interval_ms / 1000,
                    max(0, deadline - time.monotonic()),
                )
            )

    async def _finish(self) -> SuiteResult:
        await asyncio.gather(*self.active, return_exceptions=True)
        try:
            failure = None
            summaries: list[dict[str, Any]] = []
            try:
                await self._ensure_ready()
            except BaseException as error:
                failure = error
            if self.agent_endpoint is not None:
                if failure is None:
                    self.completed = await self._wait_for_endpoint_rows()
            elif failure is None or self.ingest_url:
                # Finalize independent resources even after partial preparation or API failure.
                try:
                    await self._report({"type": "finished"})
                except Exception as error:
                    if failure is None:
                        failure = error
                try:
                    summaries = await self._finish_local()
                except Exception as error:
                    if failure is None:
                        failure = error
            if failure is not None:
                raise failure
            hosted = self._hosted()
            if hosted:
                if self.hosted_runs is not None:
                    results = await wait_for_eval_runs(
                        self.client,
                        self.hosted_runs,
                        wait_ms=self.suite.eval_wait_ms,
                        poll_interval_ms=self.suite.eval_poll_interval_ms,
                        query_url=self.destination.query_url,
                    )
                else:
                    evidence = [
                        self.evidence[(row.id, row.attempt)]
                        for row in self.completed
                        if row.status == "done"
                    ]
                    results = (
                        await evaluate_eval_run(
                            self.client,
                            self.id,
                            evaluators=[evaluator_name(e) for e in hosted],
                            evaluator_pins=hosted_pins(hosted),
                            trace_evidence=evidence,
                            query_url=self.destination.query_url,
                            wait_ms=self.suite.eval_wait_ms,
                            poll_interval_ms=self.suite.eval_poll_interval_ms,
                        )
                    )["evaluators"]
                for result in results:
                    entry = next(
                        e for e in hosted if evaluator_name(e) == result["evaluator"]
                    )
                    output = entry.evaluator.output
                    returned = {
                        outcome["traceId"]: outcome
                        for outcome in result.pop("outcomes")
                    }
                    for row in self.completed:
                        outcome = returned.get(
                            row.trace_id,
                            {
                                "state": "ungraded",
                                "reason": "trace unavailable",
                                "traceId": row.trace_id or "",
                            },
                        )
                        row.verdicts.append(
                            assess_verdict(
                                entry,
                                {
                                    "evaluator": result["evaluator"],
                                    "runId": result["runId"],
                                    "url": result["url"],
                                    **outcome,
                                },
                                output,
                            )
                        )
                    summaries.append(result)
            detail = await read_details(
                self.client, self.id, query_url=self.destination.query_url
            )
            replay = detail["replay"]
            order = {key: i for i, key in enumerate(self.runs)}
            result = self._result(
                replay["status"],
                sorted(self.completed, key=lambda r: (order[r.id], r.attempt)),
                replay["counts"],
                summaries,
                traces_expire_at=replay["traces_expire_at"],
                traces_expired=replay["traces_expired"],
            )
            if self.verdict_config is not None:
                result.verdict = await self._read_verdict()
        except BaseException:
            if self.execution:
                try:
                    await self.execution.finish()
                except Exception:
                    pass
            raise
        if self.execution:
            await self.execution.finish()
        return result


def hosted_pins(hosted: list[Evaluator]) -> dict[str, dict[str, Any]]:
    """The eval id and program version each pinned hosted evaluator must run at."""
    pins = {}
    for entry in hosted:
        e = entry.evaluator
        identity = e.expected if isinstance(e, EvalProgram) else None
        if identity:
            pins[e.slug] = {
                "expectedEvalId": str(identity.eval_id),
                "expectedProgramVersion": identity.program_version,
            }
        elif getattr(e, "kind", None) == "portable":
            pins[e.slug] = {
                "expectedEvalId": e.artifact["evaluator"]["id"],
                "expectedProgramVersion": e.artifact["evaluator"]["programVersion"],
            }
    return pins


async def create_eval_suite_run(
    client: EvalClient,
    definition: EvalSuite,
    *,
    selection: Selection | dict[str, Any],
    destination: Destination | dict[str, Any] | None = None,
    parameters: dict[str, Any] | None = None,
    repetitions: Repetitions | dict[str, Any] | None = None,
) -> EvalSuiteRunSession:
    selected = (
        selection
        if isinstance(selection, Selection)
        else Selection.model_validate(selection)
    )
    dest = (
        destination
        if isinstance(destination, Destination)
        else Destination.model_validate(destination or {})
    )
    if definition.dataset != selected.dataset.dataset.id:
        raise ValueError("Selected dataset does not match the eval set")
    if (
        definition.dataset_version_id
        and selected.dataset.dataset.version_id != definition.dataset_version_id
    ):
        raise ValueError("Selected dataset version does not match the eval set")
    if not all(isinstance(e.evaluator, LocalEvaluator) for e in definition.evaluators):
        raise ValueError("Row-scoped sessions support local graders only")
    rows = select_rows(selected.dataset, selected.row_ids)
    return EvalSuiteRunSession(
        client,
        definition,
        selected.dataset,
        rows,
        dest,
        parameters=parameters,
        repetitions=row_repetitions(
            rows,
            selected_repetitions(
                repetitions if repetitions is not None else definition.repetitions, rows
            ),
        ),
    )


async def run_eval_suite(
    client: EvalClient,
    definition: EvalSuite,
    *,
    destination: Destination | dict[str, Any] | None = None,
    parameters: dict[str, Any] | None = None,
    run_id: str | None = None,
    selection: Selection | dict[str, Any] | None = None,
    attempt: int = 0,
    repetitions: Repetitions | dict[str, Any] | None = None,
    baseline: str | None = None,
    agent_endpoint: AgentEndpoint | dict[str, Any] | None = None,
) -> SuiteResult:
    """Run an eval set. `baseline` overrides the eval set's baseline.

    With hosted graders, Raindrop grades each row as soon as its trace settles. With
    `agent_endpoint`, Raindrop also calls the saved agent endpoint for every row instead
    of running the agent here. Only hosted graders can grade such a run.
    """
    if run_id and repetitions is not None:
        raise ValueError(
            "Run is already planned: repetitions cannot be set together with run_id"
        )
    endpoint = (
        agent_endpoint
        if isinstance(agent_endpoint, AgentEndpoint) or agent_endpoint is None
        else AgentEndpoint.model_validate(agent_endpoint)
    )
    if endpoint is not None:
        if run_id:
            raise ValueError("An agent endpoint run cannot claim a queued run_id")
        if attempt:
            raise ValueError("An agent endpoint run cannot set attempt")
        if parameters:
            raise ValueError(
                "An agent endpoint run cannot take parameters: Raindrop calls the "
                "endpoint, so the agent there runs on its own parameters"
            )
        if any(isinstance(e.evaluator, LocalEvaluator) for e in definition.evaluators):
            raise ValueError(
                "Local evaluators cannot grade a run that Raindrop sends to an agent "
                "endpoint; use saved (hosted) evaluators"
            )
    dest = (
        destination
        if isinstance(destination, Destination)
        else Destination.model_validate(destination or {})
    )
    selected = (
        selection
        if isinstance(selection, Selection)
        else Selection.model_validate(selection)
        if selection
        else None
    )
    if (
        selected
        and definition.dataset_version_id
        and definition.dataset_version_id != selected.dataset.dataset.version_id
    ):
        raise ValueError("Selected dataset version does not match the eval set")
    if selected:
        if definition.dataset != selected.dataset.dataset.id:
            raise ValueError("Selected dataset does not match the eval set")
        definition = definition.model_copy(
            update={"dataset_version_id": selected.dataset.dataset.version_id}
        )
    if definition.agent is not None and endpoint is None:
        definition.agent.start(
            parameters
        )  # Validate before publication or claiming a run.
    row_ids = selected.row_ids if selected else None
    counts: dict[str, int] | None = None
    if run_id:
        queued = await read_details(client, run_id, query_url=dest.query_url)
        replay = queued["replay"]
        if (
            replay["dataset_id"] != str(definition.dataset)
            or (definition.dataset_version_id is not None
                and replay["dataset_version_id"] != str(definition.dataset_version_id))
        ):
            raise ValueError("Queued run uses a different dataset version")
        definition = definition.model_copy(update={"dataset_version_id": replay["dataset_version_id"]})
        # A queued run already has its plan, repetitions included.
        planned, counts = queued_plan(queued)
        if row_ids is not None and row_ids != planned:
            raise ValueError("Selected rows do not match the queued run")
        row_ids = planned
    suite = await resolve_suite_evaluators(client, definition, query_url=dest.query_url)
    dataset = await read_dataset(
        client,
        suite.dataset,
        version_id=suite.dataset_version_id,
        query_url=dest.query_url,
    )
    rows = select_rows(dataset, row_ids)
    if counts is None:
        # A count the caller passed for a row outside the selection is a mistake; the
        # suite's own counts cover the whole dataset, so they are narrowed to it.
        counts = row_repetitions(
            rows,
            repetitions
            if repetitions is not None
            else selected_repetitions(suite.repetitions, rows),
        )
    session = EvalSuiteRunSession(
        client,
        suite,
        dataset,
        rows,
        dest,
        parameters=parameters,
        run_id=run_id,
        repetitions=counts,
        baseline=baseline,
        agent_endpoint=endpoint,
    )
    if endpoint is not None:
        return await session.finish()
    result = await session.run_selected(attempt=attempt)
    if run_id:
        # The run was planned elsewhere; whatever criteria it was given decide it here too.
        result.verdict = await session._read_verdict()
    return result
