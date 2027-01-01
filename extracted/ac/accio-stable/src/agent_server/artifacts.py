"""Run audit integration at common lifecycle boundaries, without Agent adapters."""

import asyncio
import os
import sys
import tempfile
import traceback
from dataclasses import asdict
from pathlib import Path

from model_proxy.artifacts import ArtifactStore
from model_proxy.diagnostics import sanitize
from model_proxy.types.config import ModelProxyConfig
from model_proxy.telemetry_run import RunExporter
from agent_server import __version__
from agent_server.types.errors import ErrorCode
from agent_server.store.segments import write_turn as write_segments


def start_run(payload, session_id, secrets, server_config=None):
    harness = payload.harness_config
    return ArtifactStore(payload.artifacts, session_id, payload.metadata, startup=sanitize({
        "argv": sys.argv, "cwd": os.getcwd(), "python": sys.version.split()[0], "harness_id": payload.harness_id,
        "stable_version": __version__, "server": server_config,
        "harness_config": {**vars(harness), "runtime": vars(harness.runtime),
                           "mcp_servers": {name: vars(value) for name, value in harness.mcp_servers.items()}},
        "model": {"url": payload.model.url, "protocol": payload.model.protocol.value,
                  "generation": vars(payload.model.generation), "extra_body": dict(payload.model.extra_body),
                  "drop_params": list(payload.model.drop_params),
                  "message_policy": payload.model.message_policy.resolved(),
                  "attempts": payload.model.attempts, "request_timeout_seconds": payload.model.request_timeout_seconds},
        "artifacts": {"root": str(payload.artifacts.root),
                      "native_history": payload.artifacts.native_history,
                      "trajectory": {"enabled": payload.artifacts.trajectory_enabled,
                                     "builder": payload.artifacts.trajectory_builder,
                                     "summary_as_cot": payload.artifacts.summary_as_cot},
                      "model_calls": {"retain": payload.artifacts.model_calls_retain}},
    }, secrets))


async def _export_failure(artifacts, config, phase, details):
    if config.langfuse is None:
        return
    exporter = RunExporter(config, artifacts)
    try:
        await exporter.start()
        turn = exporter.begin_turn(phase, name="run " + phase + " error")
        turn["log_offsets"] = {}
        await exporter.finish_turn(phase, error={"code": ErrorCode.BACKEND_ERROR.value,
                                               "message": "Run " + phase + " failed", "details": details})
    except Exception as exc:
        artifacts.event("run_error_export_pending", exception_type=type(exc).__name__, message=str(exc))
    finally:
        await exporter.close(5)


async def initialization_failed(artifacts, failures, payload, launcher):
    if artifacts is not None:
        details = {"traceback": traceback.format_exc(), "cleanup_errors": failures}
        artifacts.event("run_initialization_failed", **details)
        await _export_failure(artifacts, ModelProxyConfig(
            session_id=artifacts.session_id, provider=payload.model, metadata=payload.metadata,
            artifacts=payload.artifacts, langfuse=launcher.langfuse),
            "startup", details)
        artifacts.close("failed")


def start_turn(runtime, prompt):
    if getattr(runtime.model_proxy, "artifacts", None) is not None and runtime.model_proxy.proxy.telemetry is not None:
        runtime.model_proxy.proxy.telemetry.begin_turn(runtime.execution.turn_id, prompt)


async def persist_turn(runtime, report):
    await write_segments(runtime, report)


async def stage_native_history(runtime, stack):
    store = getattr(runtime.model_proxy, "artifacts", None)
    if store is None or store.config.native_history is not True:
        return None
    export = asyncio.create_task(runtime.harness.export_native_history())
    stop = asyncio.create_task(runtime.execution.stop_requested.wait())
    try:
        await asyncio.wait({export, stop}, return_when=asyncio.FIRST_COMPLETED)
    finally:
        stop.cancel()
        export.cancel()
        await asyncio.gather(stop, export, return_exceptions=True)
    if export.cancelled():
        if runtime.execution.stop_requested.is_set():
            return None
        raise RuntimeError("Native history export was interrupted")
    history = export.result()
    directory = stack.enter_context(tempfile.TemporaryDirectory(dir=store.root))
    pending = Path(directory) / "native_history.json"
    await asyncio.to_thread(history.write, pending, runtime.harness.id)
    return pending


async def finish_turn(runtime, report, error, safe):
    artifacts = getattr(runtime.model_proxy, "artifacts", None)
    if artifacts is None:
        return
    artifacts.event("turn_finished", turn_id=runtime.execution.turn_id, drained=bool(report and report.drained),
                    error=asdict(error) if error else None, cleanup_errors=runtime.execution.cleanup_errors)
    artifacts.checkpoint(status="ready" if safe else "failed")
    telemetry = runtime.model_proxy.proxy.telemetry
    if telemetry is not None:
        try:
            await telemetry.finish_turn(runtime.execution.turn_id, error=error)
        except Exception as exc:
            artifacts.fail(exc)


async def close_run(runtime, failures, diagnostics):
    artifacts = getattr(runtime.model_proxy, "artifacts", None)
    if artifacts is not None:
        if failures:
            await _export_failure(artifacts, runtime.model_proxy.config, "cleanup",
                                  {"failures": failures, "cleanup_errors": diagnostics})
        artifacts.event("run_closed", failures=failures, cleanup_errors=diagnostics)
        artifacts.close("failed" if failures else "closed")
