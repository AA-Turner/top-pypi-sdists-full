from __future__ import annotations

import asyncio
import logging
import traceback
from contextlib import ExitStack
from dataclasses import asdict
from typing import Optional

from agent_server.app import AgentServerContext
from agent_server import artifacts as run_artifacts
from agent_server.services.turn.common import finish_turn
from agent_server.types import harness as HarnessType
from agent_server.types.errors import ErrorCode as AgentErrorCode, HarnessError
from agent_server.types.runtime import SessionRuntime
from agent_server.types import state as AgentServerState
from agent_server.utils.time import utcnow
from model_proxy.diagnostics import sanitize, secret_values
from model_proxy.types.errors import ErrorCode
from model_proxy.types.reports import TurnScopeReport


logger = logging.getLogger(__name__)


def _proxy_failure(report: TurnScopeReport) -> Optional[AgentServerState.ErrorInfo]:
    sticky = {
        ErrorCode.GENERATION_PREEMPTED.value, ErrorCode.PARTIAL_ROLLOUT_STALENESS_EXCEEDED.value,
        ErrorCode.TRAJECTORY_VERSION_CHANGED.value, ErrorCode.MAX_STEPS_EXCEEDED.value,
    }
    for request in report.requests:
        if not request.step:
            continue
        for error in request.errors:
            if error.code in sticky:
                return AgentServerState.ErrorInfo(
                    error.code, "Model execution invalidated the Turn."
                )
    if dict(report.rejections).get(ErrorCode.MAX_STEPS_EXCEEDED.value):
        return AgentServerState.ErrorInfo(
            ErrorCode.MAX_STEPS_EXCEEDED.value,
            "Model request step limit exceeded.",
        )
    return None


async def execute_turn(
    session_id: str, turn_id: str, runtime: SessionRuntime,
) -> None:
    # The owner completes settlement even if its supervisor or an API caller
    # cancels the waiter. Repeated cancellation only requests the same stop.
    owner = asyncio.create_task(_execute_owned(session_id, turn_id, runtime))
    while True:
        try:
            await asyncio.shield(owner)
            return
        except asyncio.CancelledError:
            execution = runtime.execution
            if execution is not None and execution.turn_id == turn_id:
                execution.stop_requested.set()
                if execution.scope_id is not None:
                    try:
                        proxy = runtime.model_proxy.proxy
                        await proxy.close_admission(execution.scope_id)
                        await proxy.cancel_requests(execution.scope_id)
                    except Exception as exc:
                        execution.cleanup_errors.append(sanitize({
                            "component": "model_proxy", "operation": "proxy.cancel_on_turn_cancellation",
                            "exception_type": type(exc).__name__, "exception_message": str(exc),
                            "traceback": traceback.format_exc(),
                        }, secret_values(runtime.harness.config, runtime.model_proxy.config.provider)))
            if owner.cancelled():
                await _publish(
                    session_id, runtime, None,
                    AgentServerState.ErrorInfo(
                        AgentErrorCode.STOP_UNCONFIRMED.value, "Turn settlement was interrupted."
                    ),
                    safe=False,
                )
                return


async def _execute_owned(
    session_id: str,
    turn_id: str,
    runtime: SessionRuntime,
) -> None:
    context = AgentServerContext.get_context()
    async with context.state.locks.turn:
        session = context.state.sessions.get(session_id)
        if session is None:
            return
        record = session.turns.get(turn_id)
        if record is None or session.active_turn_id != turn_id:
            return
        if not record.stop_requested_at:
            record.updated_at = utcnow()

    if record.stop_requested_at:
        await _publish(
            session_id,
            runtime,
            None,
            AgentServerState.ErrorInfo(AgentErrorCode.CANCELLED.value, "Turn was cancelled."),
            safe=True,
        )
        return

    execution = runtime.execution
    assert execution is not None and execution.turn_id == turn_id
    try:
        execution.scope_id = await runtime.model_proxy.proxy.open_scope(turn_id)
    except Exception as exc:
        secrets = secret_values(runtime.harness.config, runtime.model_proxy.config.provider)
        await _publish(
            session_id, runtime, None,
            AgentServerState.ErrorInfo(
                AgentErrorCode.PROXY_SCOPE_FAILED.value,
                sanitize("Model Proxy scope could not be opened (%s): %s" % (type(exc).__name__, exc), secrets),
                sanitize({"component": "model_proxy", "operation": "proxy.open_scope",
                          "session_id": session_id, "turn_id": turn_id,
                          "exception_type": type(exc).__name__, "exception_message": str(exc),
                          "traceback": traceback.format_exc()}, secrets),
            ),
            safe=False,
        )
        return
    run_artifacts.start_turn(runtime, record.input.prompt)
    outputs, error = await _run(runtime, record)
    harness_error = error
    safe = True
    if error is not None or execution.stop_requested.is_set():
        safe = await _stop_execution(runtime)
    report, proxy_error = await _finish_proxy(runtime, safe)
    if not safe:
        execution.cleanup_errors.extend([asdict(proxy_error)] if proxy_error is not None else [])
        error = AgentServerState.ErrorInfo(
            AgentErrorCode.STOP_UNCONFIRMED.value, "Harness stop could not be confirmed.",
            {"component": "harness", "operation": "harness.stop",
             "timeout_seconds": context.config.timeouts.stop_seconds},
        )
    elif proxy_error is not None:
        error = proxy_error
        safe = False
    elif report is not None:
        # A CLI may exit unsuccessfully because of the proxy rejection. Keep
        # the concrete invalidation reason instead of its generic transport error.
        if error is None or error.code == AgentErrorCode.BACKEND_ERROR.value:
            error = _proxy_failure(report) or error
    if harness_error is not None and error is not None and error is not harness_error:
        error = AgentServerState.ErrorInfo(
            error.code, error.message, {**error.details, "cause": asdict(harness_error)},
        )
    await _publish(session_id, runtime, report, error, safe=safe, outputs=outputs)


async def _run(
    runtime: SessionRuntime, record: AgentServerState.TurnRecord,
) -> tuple[Optional[list[dict]], Optional[AgentServerState.ErrorInfo]]:
    context = AgentServerContext.get_context()
    execution = runtime.execution
    assert execution is not None
    if execution.stop_requested.is_set():
        return None, None
    execution.run_task = context.supervisor.spawn(runtime.harness.run(record.input))
    stop_waiter = asyncio.create_task(execution.stop_requested.wait())
    try:
        done, _ = await asyncio.wait(
            {execution.run_task, stop_waiter},
            timeout=context.config.timeouts.turn_seconds,
            return_when=asyncio.FIRST_COMPLETED,
        )
        if execution.run_task in done:
            return execution.run_task.result(), None
        if stop_waiter in done:
            return None, None
        return None, AgentServerState.ErrorInfo(
            AgentErrorCode.BACKEND_TIMEOUT.value, "Harness Turn timed out.",
            {"component": "harness", "operation": "harness.run",
             "timeout_seconds": context.config.timeouts.turn_seconds},
        )
    except asyncio.CancelledError:
        execution.stop_requested.set()
        return None, None
    except Exception as exc:
        secrets = secret_values(runtime.harness.config, runtime.model_proxy.config.provider)
        return None, AgentServerState.ErrorInfo(
            AgentErrorCode.BACKEND_ERROR.value,
            sanitize("Harness execution failed (%s): %s" % (type(exc).__name__, exc), secrets),
            sanitize({
                **(exc.details if isinstance(exc, HarnessError) else {}),
                "component": "harness", "operation": "harness.run",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "traceback": traceback.format_exc(),
            }, secrets),
        )
    finally:
        stop_waiter.cancel()


async def _stop_execution(runtime: SessionRuntime) -> bool:
    context = AgentServerContext.get_context()
    execution = runtime.execution
    assert execution is not None and execution.scope_id is not None
    try:
        await runtime.model_proxy.proxy.close_admission(execution.scope_id)
    except Exception as exc:
        execution.cleanup_errors.append(sanitize({
            "component": "model_proxy", "operation": "proxy.close_admission",
            "exception_type": type(exc).__name__, "exception_message": str(exc),
            "traceback": traceback.format_exc(),
        }, secret_values(runtime.harness.config, runtime.model_proxy.config.provider)))
    # Start stop before cancelling run: adapters may clear native execution
    # identifiers in run's finally block.
    stop_task = context.supervisor.spawn(runtime.harness.stop())
    deadline = asyncio.get_running_loop().time() + context.config.timeouts.stop_seconds
    try:
        await runtime.model_proxy.proxy.cancel_requests(execution.scope_id)
    except Exception as exc:
        execution.cleanup_errors.append(sanitize({
            "component": "model_proxy", "operation": "proxy.cancel_requests",
            "exception_type": type(exc).__name__, "exception_message": str(exc),
            "traceback": traceback.format_exc(),
        }, secret_values(runtime.harness.config, runtime.model_proxy.config.provider)))
    try:
        done, _ = await asyncio.wait(
            {stop_task}, timeout=context.config.timeouts.stop_seconds,
        )
        confirmed = bool(done) and (
            stop_task.result().status is HarnessType.HarnessStopStatus.STOPPED
        )
    except (Exception, asyncio.CancelledError) as exc:
        confirmed = False
        execution.cleanup_errors.append(sanitize({
            "component": "harness", "operation": "harness.stop",
            "exception_type": type(exc).__name__, "exception_message": str(exc),
            "traceback": traceback.format_exc(),
        }, secret_values(runtime.harness.config, runtime.model_proxy.config.provider)))
    finally:
        if not stop_task.done():
            stop_task.cancel()
    run_task = execution.run_task
    if not stop_task.done():
        if run_task is not None:
            run_task.cancel()
        return False
    if run_task is None:
        return confirmed
    if run_task.done():
        return confirmed or (not run_task.cancelled() and run_task.exception() is None)
    if confirmed:
        run_task.cancel()
    done, _ = await asyncio.wait(
        {run_task}, timeout=max(0, deadline - asyncio.get_running_loop().time()),
    )
    if not done:
        run_task.cancel()
        return False
    return confirmed or (not run_task.cancelled() and run_task.exception() is None)


async def _finish_proxy(
    runtime: SessionRuntime, stopped: bool,
) -> tuple[Optional[TurnScopeReport], Optional[AgentServerState.ErrorInfo]]:
    execution = runtime.execution
    assert execution is not None and execution.scope_id is not None
    report = None
    operation = "proxy.close_admission"
    secrets = secret_values(runtime.harness.config, runtime.model_proxy.config.provider)
    try:
        proxy = runtime.model_proxy.proxy
        await proxy.close_admission(execution.scope_id)
        operation = "proxy.drain"
        report = await _drain_proxy(runtime)
        if not report.drained:
            operation = "proxy.cancel_requests"
            await proxy.cancel_requests(execution.scope_id)
            return report, AgentServerState.ErrorInfo(
                AgentErrorCode.PROXY_DRAIN_FAILED.value, "Model Proxy did not drain safely.",
                {"component": "model_proxy", "operation": "proxy.drain",
                 "scope_id": execution.scope_id, "inflight": report.inflight,
                 "cleanup_errors": [asdict(error) for request in report.requests for error in request.cleanup_errors]},
            )
        if stopped:
            operation = "proxy.finish_scope"
            report = await proxy.finish_scope(execution.scope_id)
        return report, None
    except Exception as exc:
        details = sanitize({"component": "model_proxy", "operation": operation,
                            "scope_id": execution.scope_id,
                            "exception_type": type(exc).__name__, "exception_message": str(exc),
                            "traceback": traceback.format_exc()}, secrets)
        message = sanitize("Model Proxy scope cleanup failed (%s): %s" % (type(exc).__name__, exc), secrets)
        try:
            report = await runtime.model_proxy.proxy.snapshot(execution.scope_id)
        except Exception as snapshot_exc:
            details["cleanup_errors"] = [sanitize({
                "component": "model_proxy", "operation": "proxy.snapshot",
                "exception_type": type(snapshot_exc).__name__, "exception_message": str(snapshot_exc),
                "traceback": traceback.format_exc(),
            }, secrets)]
        return report, AgentServerState.ErrorInfo(
            AgentErrorCode.PROXY_DRAIN_FAILED.value, message, details,
        )


async def _drain_proxy(runtime: SessionRuntime) -> TurnScopeReport:
    context = AgentServerContext.get_context()
    execution = runtime.execution
    assert execution is not None and execution.scope_id is not None
    proxy = runtime.model_proxy.proxy
    drain = asyncio.create_task(proxy.drain(
        execution.scope_id, context.config.timeouts.proxy_drain_seconds,
    ))
    stop = asyncio.create_task(execution.stop_requested.wait())
    try:
        done, _ = await asyncio.wait({drain, stop}, return_when=asyncio.FIRST_COMPLETED)
        if stop in done:
            await proxy.cancel_requests(execution.scope_id)
        return await drain
    finally:
        stop.cancel()
        if not drain.done():
            drain.cancel()


async def _with_proxy_errors(
    runtime: SessionRuntime, report: TurnScopeReport, error: AgentServerState.ErrorInfo,
) -> AgentServerState.ErrorInfo:
    execution = runtime.execution
    assert execution is not None
    attributions = await runtime.trajectory_storage.request_attributions(execution.turn_id)
    model_errors = [
        {
            "request_id": request.request_id, "step": request.step,
            "outcome": request.outcome, "upstream_status": request.upstream_status,
            "upstream_attempts": request.upstream_attempts,
            **asdict(failure), **attributions.get(request.request_id, {}),
        }
        for request in report.requests for failure in request.errors
        if failure.source in {"upstream", "transport"}
    ]
    local_errors = [
        {"request_id": request.request_id, "step": request.step, **asdict(failure)}
        for request in report.requests for failure in request.errors
        if failure.source not in {"upstream", "transport"}
    ]
    error = AgentServerState.ErrorInfo(error.code, error.message, {
        **error.details, **({"proxy_errors": local_errors} if local_errors else {}),
    })
    if model_errors:
        error = AgentServerState.ErrorInfo(
            error.code,
            "%s Model Proxy failures observed: %s."
            % (error.message, ", ".join(sorted({item["code"] for item in model_errors}))),
            {**error.details, "model_errors": model_errors},
        )
    return error


async def _publish(
    session_id: str, runtime: SessionRuntime,
    report: Optional[TurnScopeReport],
    error: Optional[AgentServerState.ErrorInfo], *, safe: bool,
    outputs: Optional[list[dict]] = None,
) -> None:
    execution = runtime.execution
    assert execution is not None
    with ExitStack() as stack:
        trajectory_written, error = await _persist(runtime, report, error)
        pending = None
        if safe and error is None and not execution.stop_requested.is_set():
            try:
                pending = await run_artifacts.stage_native_history(runtime, stack)
            except Exception as exc:
                error = _history_failure(runtime, exc)
        await _complete_turn(session_id, runtime, report, error, safe, trajectory_written, pending, outputs)


def _history_failure(runtime, exc):
    secrets = secret_values(runtime.harness.config, runtime.model_proxy.config.provider)
    return AgentServerState.ErrorInfo(
        AgentErrorCode.NATIVE_HISTORY_WRITE_FAILED.value,
        sanitize(f"Native history export failed ({type(exc).__name__}): {exc}", secrets),
        sanitize({**(exc.details if isinstance(exc, HarnessError) else {}),
                  "component": "agent_server", "operation": "native_history.export",
                  "session_id": runtime.harness.context.session_id, "turn_id": runtime.execution.turn_id,
                  "exception_type": type(exc).__name__, "exception_message": str(exc),
                  "traceback": traceback.format_exc()}, secrets),
    )


async def _persist(runtime, report, error):
    trajectory_written = False
    try:
        await run_artifacts.persist_turn(runtime, report)
        trajectory_written = True
    except Exception as exc:
        secrets = secret_values(runtime.harness.config, runtime.model_proxy.config.provider)
        error = AgentServerState.ErrorInfo(
            AgentErrorCode.TRAJECTORY_WRITE_FAILED.value,
            sanitize("Turn trajectory write failed (%s): %s" % (type(exc).__name__, exc), secrets),
            sanitize({
                **({"cause": asdict(error)} if error is not None else {}),
                "component": "agent_server", "operation": "trajectory.write_turn",
                "exception_type": type(exc).__name__,
                "exception_message": str(exc),
                "traceback": traceback.format_exc(),
            }, secrets),
        )
    return trajectory_written, error


async def _turn_error(session_id, runtime, execution, error, report):
    if execution.stop_requested.is_set() and error is None:
        error = AgentServerState.ErrorInfo(AgentErrorCode.CANCELLED.value, "Turn was cancelled.")
    if error is not None:
        error = AgentServerState.ErrorInfo(error.code, error.message, {
            **error.details, "session_id": session_id, "turn_id": execution.turn_id,
            **({"cleanup_errors": [*error.details.get("cleanup_errors", []), *execution.cleanup_errors]}
               if execution.cleanup_errors else {}),
        })
    if error is not None and report is not None:
        error = await _with_proxy_errors(runtime, report, error)
    return error


async def _complete_turn(session_id, runtime, report, error, safe, trajectory_written, pending, outputs):
    context = AgentServerContext.get_context()
    execution = runtime.execution
    assert execution is not None
    error = await _turn_error(session_id, runtime, execution, error, report)
    async with context.state.locks.turn:
        session = context.state.sessions.get(session_id)
        if session is None:
            return
        record = session.turns.get(execution.turn_id)
        if (
            record is None
            or record.completed_at is not None
        ):
            return
        if not trajectory_written:
            runtime.trajectory_write_failed = True
        if safe and execution.stop_requested.is_set():
            error = error or AgentServerState.ErrorInfo(AgentErrorCode.CANCELLED.value, "Turn was cancelled.")
        # The final cancellation check, swap and outcome decision must not yield.
        if pending is not None and error is None:
            try:
                pending.replace(runtime.model_proxy.artifacts.root / pending.name)
            except OSError as exc:
                error = _history_failure(runtime, exc)
        execution.outcome_decided = True

    # Keep the Turn active until telemetry has consumed this Turn's logs.
    await run_artifacts.finish_turn(runtime, report, error, safe)
    async with context.state.locks.turn:
        if trajectory_written and report is not None and report.drained:
            # No callbacks remain. Publish the terminal record without yielding
            # after release so exit recovery cannot overwrite an emptied Turn.
            await runtime.trajectory_storage.release_turn(execution.turn_id)
        record.proxy_report = report
        record.error = error
        if not safe or record.error is not None:
            runtime.harness.status = HarnessType.HarnessStatus.ERROR
        else:
            assert report is not None
            record.outputs = outputs
            record.backend_session_id = runtime.harness.resume_session_id
            session.backend_session_id = record.backend_session_id
            runtime.harness.status = HarnessType.HarnessStatus.COMPLETED
        finish_turn(session, record)
