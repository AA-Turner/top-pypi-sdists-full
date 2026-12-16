"""Execute the existing portable JavaScript evaluator ABI in a bounded QuickJS sandbox."""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Literal

import rfc8785
from pydantic import Field

from .agents import invoke
from .client import EvalClient
from .datasets import read_dataset
from .models import Dataset, LocalEvaluatorContext, Model, Output, ReferenceOutput, parse_verdict
from .trace_tools import without_case_context


class PortableEvalLimits(Model):
    memory_bytes: int = Field(default=32 * 1024 * 1024, gt=0)
    stack_bytes: int = Field(default=64 * 1024, gt=0)
    timeout_ms: float | None = Field(default=None, gt=0)
    max_input_bytes: int = Field(default=4 * 1024 * 1024, gt=0)
    max_output_bytes: int = Field(default=4 * 1024 * 1024, gt=0)
    judge_timeout_ms: float = Field(default=30000, gt=0)
    judge_concurrency: int = Field(default=4, gt=0)


class PortableEvaluator(Model):
    kind: str = "portable"
    artifact: dict[str, Any]
    expected_sha256: str | None = None
    judge: Callable[..., Any] | None = Field(default=None, exclude=True)
    limits: PortableEvalLimits = Field(default_factory=PortableEvalLimits)
    slug: str
    name: str
    output: Output
    scope: str = "trace"


class PortableJudgeRequest(Model):
    text: str
    output_type: Literal["boolean", "score", "preference"]
    trace: dict[str, Any]
    reference_output: ReferenceOutput | None = None
    row_metadata: dict[str, str] = Field(default_factory=dict)
    rubric: str


def _quickjs() -> Any:
    try:
        import quickjs

        return quickjs
    except ImportError as error:
        raise ImportError(
            'Portable evaluator execution needs pip install "raindrop-ai[portable]"'
        ) from error


def verify_portable_eval_artifact(
    artifact: dict[str, Any], *, expected_sha256: str | None = None
) -> dict[str, Any]:
    expected = {
        "format",
        "formatVersion",
        "runtimeAbi",
        "evaluator",
        "traceProjectionVersion",
        "source",
        "sha256",
    }
    # Sent for SDKs before 2.0, which require it. Not read or checked here.
    if (
        set(artifact) - {"traceProjectionSha256"} != expected
        or artifact["format"] != "raindrop.eval-program"
        or isinstance(artifact["formatVersion"], bool)
        or artifact["formatVersion"] != 1
        or artifact["runtimeAbi"] != "raindrop-eval-v3"
    ):
        raise ValueError("Invalid portable evaluator artifact")
    if (
        isinstance(artifact["traceProjectionVersion"], bool)
        or artifact["traceProjectionVersion"] != 1
    ):
        raise ValueError("Portable evaluator targets a different trace projection")
    identity = artifact["evaluator"]
    from uuid import UUID

    UUID(identity["id"])
    if (
        set(identity)
        != {"id", "slug", "programVersion", "executionMode", "outputType", "scope"}
        or identity["scope"] != "trace"
        or identity["outputType"] not in ("boolean", "score", "number", "preference")
        or identity["executionMode"] not in ("judge", "deterministic")
    ):
        raise ValueError("Invalid portable evaluator identity")
    if (
        not isinstance(identity["programVersion"], int)
        or isinstance(identity["programVersion"], bool)
        or identity["programVersion"] < 1
        or not identity["slug"]
        or not isinstance(artifact["source"], str)
        or not artifact["source"]
    ):
        raise ValueError("Invalid portable evaluator version or source")
    digest = hashlib.sha256(
        rfc8785.dumps(
            {key: value for key, value in artifact.items() if key != "sha256"}
        )
    ).hexdigest()
    if digest != artifact["sha256"] or (
        expected_sha256 is not None and digest != expected_sha256
    ):
        raise ValueError("Portable artifact does not match its content pin")
    return artifact


def import_portable_evaluator(
    artifact: dict[str, Any],
    *,
    expected_sha256: str | None = None,
    name: str | None = None,
    judge: Callable[..., Any] | None = None,
    limits: PortableEvalLimits | dict[str, Any] | None = None,
) -> PortableEvaluator:
    verified = verify_portable_eval_artifact(artifact, expected_sha256=expected_sha256)
    return PortableEvaluator(
        artifact=verified,
        expected_sha256=expected_sha256,
        name=name or verified["evaluator"]["slug"],
        judge=judge,
        limits=limits or PortableEvalLimits(),
        slug=verified["evaluator"]["slug"],
        output=verified["evaluator"]["outputType"],
    )


async def evaluate_portable_evaluator(
    evaluator: PortableEvaluator,
    *,
    traces: list[dict[str, Any]],
    seed: str,
    contexts: list[LocalEvaluatorContext] | None = None,
) -> dict[str, Any]:
    artifact = verify_portable_eval_artifact(
        evaluator.artifact, expected_sha256=evaluator.expected_sha256
    )
    if contexts is not None and (
        len(contexts) != len(traces)
        or any(
            context.trace["event"]["id"] != trace["event"]["id"]
            for context, trace in zip(contexts, traces)
        )
    ):
        raise ValueError("Portable contexts must match traces exactly, in slice order")
    traces = [without_case_context(trace) for trace in traces]
    by_id = {trace["event"]["id"]: trace for trace in traces}
    if len(by_id) != len(traces):
        raise ValueError("Portable trace ids must be unique")
    context_by_id = {}
    rows = []
    for trace, context in zip(traces, contexts or []):
        reference = context.reference_output
        if reference is not None and reference.trace is not None:
            reference = reference.model_copy(update={"trace": without_case_context(reference.trace)})
            context = context.model_copy(update={"reference_output": reference})
        trace_id = trace["event"]["id"]
        context_by_id[trace_id] = context
        row = {"rowId": trace_id, "candidate": {"trace": trace}, "rowMetadata": context.row_metadata}
        if reference is not None:
            row["referenceOutput"] = reference.wire()
        rows.append(row)
    limits = evaluator.limits
    payload = json.dumps(
        {"traces": traces, "rows": rows, "seed": seed},
        ensure_ascii=False,
        allow_nan=False,
    )
    if len(payload.encode()) > limits.max_input_bytes:
        raise ValueError("Portable input exceeds max_input_bytes")
    timeout_ms = limits.timeout_ms or (
        60000 if artifact["evaluator"]["executionMode"] == "judge" else 1000
    )
    deadline = time.monotonic() + timeout_ms / 1000
    vm = _quickjs().Context()
    vm.set_memory_limit(limits.memory_bytes)
    vm.set_max_stack_size(limits.stack_bytes)
    vm.set_time_limit(timeout_ms / 1000)
    vm.eval(
        "var __hostQueue = []; var __hostWaiters = {}; var __done = false; var __output; var __error; globalThis.__raindrop_eval_judge = function(raw) { return new Promise(function(resolve) { var request = JSON.parse(raw); __hostQueue.push(request); __hostWaiters[request.requestId] = resolve; }); };"
    )
    vm.eval(artifact["source"])
    vm.eval(
        "__raindrop_eval_run("
        + json.dumps(payload)
        + ").then(function(value) { __output = value; __done = true; }, function(error) { __error = String(error); __done = true; });"
    )

    async def judge(request: dict[str, Any]) -> dict[str, Any]:
        request_id = request.get("requestId", "unknown")
        try:
            if (
                request.get("type") != "judge_request"
                or request["traceId"] not in by_id
                or evaluator.judge is None
            ):
                raise ValueError("Judge unavailable")
            remaining_seconds = deadline - time.monotonic()
            if remaining_seconds <= 0:
                raise TimeoutError("Judge deadline exceeded")
            context = context_by_id.get(request["traceId"])
            verdict = await asyncio.wait_for(
                invoke(
                    evaluator.judge,
                    PortableJudgeRequest(
                        trace=by_id[request["traceId"]],
                        text=request["text"],
                        output_type=request["outputType"],
                        reference_output=context.reference_output if context is not None else None,
                        row_metadata=context.row_metadata if context is not None else {},
                        rubric=request["rubric"][:40000],
                    ),
                ),
                timeout=min(
                    limits.judge_timeout_ms / 1000,
                    remaining_seconds,
                ),
            )
            return {
                "type": "judge_response",
                "requestId": request_id,
                "status": "completed",
                "result": parse_verdict(request["outputType"], verdict),
            }
        except Exception:
            return {
                "type": "judge_response",
                "requestId": request_id,
                "status": "unavailable",
                "message": "Judge unavailable",
            }

    def respond(response: dict[str, Any]) -> None:
        vm.eval(
            "__hostWaiters["
            + json.dumps(response["requestId"])
            + "]("
            + json.dumps(json.dumps(response))
            + "); delete __hostWaiters["
            + json.dumps(response["requestId"])
            + "];"
        )

    pending: set[asyncio.Task[dict[str, Any]]] = set()
    try:
        while not vm.eval("__done"):
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Portable evaluator exceeded {timeout_ms}ms")
            vm.set_time_limit(max(0.001, deadline - time.monotonic()))
            # Drain JS microtasks before waiting for host I/O: separate promise
            # continuations can each enqueue a judge request in the same turn.
            while vm.execute_pending_job():
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Portable evaluator exceeded {timeout_ms}ms")
            # Keep queued evidence inside the memory-limited VM. Only active
            # callback slots cross into Python tasks.
            capacity = limits.judge_concurrency - len(pending)
            requests = json.loads(
                vm.eval(f"JSON.stringify(__hostQueue.splice(0, {capacity}))")
            )
            for request in requests:
                pending.add(asyncio.create_task(judge(request)))
            if pending:
                completed, pending = await asyncio.wait(
                    pending, return_when=asyncio.FIRST_COMPLETED
                )
                for task in completed:
                    respond(task.result())
            else:
                await asyncio.sleep(0)
    finally:
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    if vm.eval("__error !== undefined"):
        raise RuntimeError("Portable evaluator failed: " + vm.eval("__error"))
    raw = vm.eval("__output")
    if not isinstance(raw, str) or len(raw.encode()) > limits.max_output_bytes:
        raise ValueError("Portable output exceeds max_output_bytes or is invalid")
    envelope = json.loads(raw)
    if envelope.get("type") != "result":
        raise ValueError("Invalid portable result envelope")
    result = envelope["result"]
    stats = result["stats"]
    for key in ("traceCount", "hydratedCount", "judgeCalls", "skippedRows"):
        if (
            isinstance(stats[key], bool)
            or not isinstance(stats[key], (int, float))
            or stats[key] < 0
            or int(stats[key]) != stats[key]
        ):
            raise ValueError("Invalid portable result statistics")
    duration = stats["durationMs"]
    if (
        isinstance(duration, bool)
        or not isinstance(duration, (int, float))
        or not math.isfinite(duration)
        or duration < 0
        or stats["skippedReason"] not in (None, "no trace")
    ):
        raise ValueError("Invalid portable result statistics")
    if not isinstance(result["failures"], list) or any(
        not isinstance(message, str) for message in result["failures"]
    ):
        raise ValueError("Invalid portable failures")
    if result["stats"]["traceCount"] != len(traces):
        raise ValueError("Inconsistent portable trace count")
    returned = set()
    for outcome in result["outcomes"]:
        trace_id = outcome["traceId"]
        if trace_id not in by_id or trace_id in returned:
            raise ValueError(
                "Portable evaluator returned duplicate or foreign trace ids"
            )
        returned.add(trace_id)
        if outcome["state"] == "graded":
            parse_verdict(
                evaluator.output,
                {
                    k: outcome[k]
                    for k in ("pass", "score", "value", "preference", "note")
                    if k in outcome
                },
            )
        elif outcome["state"] == "errored":
            if not isinstance(outcome.get("message"), str):
                raise ValueError("Invalid portable error outcome")
        elif outcome["state"] == "ungraded":
            if outcome.get("reason") not in (
                "not sampled",
                "trace unavailable",
                "content unreadable",
            ):
                raise ValueError("Invalid portable ungraded outcome")
        else:
            raise ValueError("Invalid portable outcome state")
    if returned != set(by_id):
        raise ValueError("Portable evaluator omitted a trace")
    return result


async def pull_eval(
    client: EvalClient,
    *,
    dataset: str,
    evaluators: list[str],
    snapshot_path: str,
    judges: dict[str, Callable[..., Any]] | None = None,
    query_url: str | None = None,
) -> dict[str, Any]:
    if not evaluators or len(set(evaluators)) != len(evaluators):
        raise ValueError("Pulled evaluators must be nonempty and unique")
    dataset_data = (await read_dataset(client, dataset, query_url=query_url)).model_dump(mode="json")
    from urllib.parse import quote

    pulled = []
    for slug in evaluators:
        data = (
            await client.request(
                "GET", f"/v1/evals/{quote(slug, safe='')}", query_url=query_url
            )
        )["data"]
        artifact = verify_portable_eval_artifact(data["artifact"])
        if data["slug"] != slug or artifact["evaluator"]["slug"] != slug:
            raise ValueError("Pulled artifact identity mismatch")
        pulled.append(
            {
                "slug": slug,
                "name": data["name"],
                "artifact": artifact,
                "expectedSha256": artifact["sha256"],
            }
        )
    snapshot = {
        "schemaVersion": 2,
        "pulledAt": datetime.now(timezone.utc).isoformat(),
        "dataset": dataset_data,
        "datasetSha256": hashlib.sha256(rfc8785.dumps(dataset_data)).hexdigest(),
        "evaluators": pulled,
    }
    path = Path(snapshot_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    from tempfile import NamedTemporaryFile

    with NamedTemporaryFile(
        mode="w", dir=path.parent, encoding="utf-8", delete=False
    ) as temp:
        json.dump(snapshot, temp, ensure_ascii=False)
        temp.flush()
        import os

        os.fsync(temp.fileno())
        temporary = Path(temp.name)
    try:
        loaded = load_eval_snapshot(str(temporary), judges=judges)
        temporary.replace(path)
        loaded["snapshotPath"] = snapshot_path
        return loaded
    finally:
        temporary.unlink(missing_ok=True)


def load_eval_snapshot(
    snapshot_path: str, *, judges: dict[str, Callable[..., Any]] | None = None
) -> dict[str, Any]:
    snapshot = json.loads(Path(snapshot_path).read_text())
    if snapshot["schemaVersion"] != 2:
        raise ValueError("Unsupported eval snapshot version; download a new snapshot with pull_eval")
    data = snapshot["dataset"]
    if hashlib.sha256(rfc8785.dumps(data)).hexdigest() != snapshot["datasetSha256"]:
        raise ValueError("Eval snapshot dataset checksum is invalid")
    dataset = Dataset.model_validate(data)
    evaluators = []
    for entry in snapshot["evaluators"]:
        evaluator = import_portable_evaluator(
            entry["artifact"],
            expected_sha256=entry["expectedSha256"],
            name=entry["name"],
            judge=(judges or {}).get(entry["slug"]),
        )
        if evaluator.slug != entry["slug"]:
            raise ValueError("Eval snapshot evaluator has mismatched identity")
        evaluators.append(evaluator)
    return {"dataset": dataset, "evaluators": evaluators, "snapshotPath": snapshot_path}


async def evaluate_portable_grader(
    grader: PortableEvaluator,
    *,
    traces: list[dict[str, Any]],
    seed: str,
    contexts: list[LocalEvaluatorContext] | None = None,
) -> dict[str, Any]:
    return await evaluate_portable_evaluator(
        grader, traces=traces, seed=seed, contexts=contexts
    )


async def pull_eval_set(
    client: EvalClient,
    *,
    dataset: str,
    graders: list[str],
    snapshot_path: str,
    judges: dict[str, Callable[..., Any]] | None = None,
    query_url: str | None = None,
) -> dict[str, Any]:
    """Save a portable eval set using the existing snapshot format."""
    snapshot = await pull_eval(
        client,
        dataset=dataset,
        evaluators=graders,
        snapshot_path=snapshot_path,
        judges=judges,
        query_url=query_url,
    )
    snapshot["graders"] = snapshot.pop("evaluators")
    return snapshot


def load_eval_set_snapshot(
    snapshot_path: str, *, judges: dict[str, Callable[..., Any]] | None = None
) -> dict[str, Any]:
    snapshot = load_eval_snapshot(snapshot_path, judges=judges)
    snapshot["graders"] = snapshot.pop("evaluators")
    return snapshot
