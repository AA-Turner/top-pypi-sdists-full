from __future__ import annotations

import asyncio
import copy
import traceback

from model_proxy.server import ModelProxyServer
from model_proxy.diagnostics import sanitize, secret_values
from model_proxy.types.config import ModelProxyConfig

from agent_server.app import AgentServerContext
from agent_server.artifacts import start_run, initialization_failed
from agent_server.services.session.materialize import prepare_harness_async
from agent_server.services.session.resources import (
    initialize_resources,
    rollback_resources,
)
from agent_server.types import harness as HarnessType
from agent_server.types.errors import ApiError, ErrorCode
from agent_server.types.runtime import SessionRuntime
from agent_server.types.session import CreateSessionInput, CreateSessionResult
from agent_server.types import state as AgentServerState
from agent_server.utils.ids import new_session_id


async def create_session(
    payload: CreateSessionInput,
) -> CreateSessionResult:
    context = AgentServerContext.get_context()

    # ``session_id`` is allocated by the caller before the
    # Agent Server exists. It becomes the public Session identity used by the
    # Session/Turn APIs and Model Proxy.  Standalone callers may omit it and
    # let this process allocate the same identity locally.
    session_id = payload.session_id or new_session_id(payload.harness_id)
    harness = None
    model_proxy = None
    secrets = secret_values(payload.model, payload.harness_config, context.config.model_proxy.langfuse)
    artifacts = None
    operation = "artifacts.start"
    try:
        # Construction is synchronous. Reserve and publish under the same lock,
        # before initialization starts yielding to concurrent Create requests.
        async with context.state.locks.lifecycle:
            if context.sessions:
                raise ApiError(409, ErrorCode.CREATE_ALREADY_CALLED.value,
                               "Create Session has already been called for this process.")
            artifacts = start_run(payload, session_id, secrets, context.public_config())
            operation = "harness.construct"
            harness = context.harness_manager.create(
                payload.harness_id, payload.harness_config,
                HarnessType.HarnessContext(session_id=session_id, metadata=payload.metadata))
            operation = "proxy.construct"
            proxy_config = ModelProxyConfig(
                session_id=session_id, provider=payload.model, metadata=payload.metadata,
                port=context.config.model_proxy.port, artifacts=payload.artifacts,
                health_check_interval_seconds=context.config.model_proxy.health_check_interval_seconds,
                langfuse=context.config.model_proxy.langfuse,
                instance_name=context.config.model_proxy.instance_name)
            model_proxy = ModelProxyServer.from_config(proxy_config, artifact_store=artifacts)
            runtime = SessionRuntime(harness=harness, model_proxy=model_proxy)
            context.sessions[session_id] = runtime
            context.state.server_status = AgentServerState.ServerStatus.INITIALIZING
    except ApiError as exc:
        failures = await rollback_resources(harness, model_proxy)
        await initialization_failed(artifacts, failures, payload, context.config.model_proxy)
        exc.details = {**(exc.details or {}), "cleanup_errors": failures} if failures else exc.details
        raise
    except BaseException as exc:
        failures = await rollback_resources(harness, model_proxy)
        await initialization_failed(artifacts, failures, payload, context.config.model_proxy)
        error = AgentServerState.ErrorInfo(
            ErrorCode.BACKEND_ERROR.value,
            sanitize("Harness construction failed (%s): %s" % (type(exc).__name__, exc), secrets),
            sanitize({"component": "agent_server", "operation": operation, "session_id": session_id,
                      "exception_type": type(exc).__name__, "exception_message": str(exc),
                      "traceback": traceback.format_exc(), "cleanup_errors": failures}, secrets))
        if isinstance(exc, asyncio.CancelledError):
            raise
        raise ApiError(502, error.code, error.message, error.details) from exc

    assert model_proxy is not None
    await _initialize(context, runtime, payload, artifacts, secrets)

    if artifacts is not None and harness.detected_version is not None:
        artifacts.checkpoint(startup={**artifacts.run["startup"], "harness_version": harness.detected_version})
    await context.publish_session()
    if artifacts is not None:
        artifacts.checkpoint(status="ready")

    return CreateSessionResult(
        status=AgentServerState.ServerStatus.READY.value,
        context={
            "runtime_id": runtime.id,
            "harness_id": harness.id,
            "session_id": session_id,
            "metadata": copy.deepcopy(dict(harness.context.metadata)),
        },
        config=context.public_config(),
    )


async def _initialize(context, runtime, payload, artifacts, secrets):
    harness, model_proxy = runtime.harness, runtime.model_proxy
    session_id = harness.context.session_id
    operation = "harness.materialize"
    try:
        await prepare_harness_async(harness.config)
        operation = "resources.initialize"
        await initialize_resources(model_proxy, harness)
    except BaseException as exc:
        failures = await rollback_resources(harness, model_proxy)
        await initialization_failed(artifacts, failures, payload, context.config.model_proxy)
        error = AgentServerState.ErrorInfo(
            ErrorCode.BACKEND_ERROR.value,
            sanitize("Harness initialization failed (%s): %s" % (type(exc).__name__, exc), secrets),
            sanitize({
                "component": "agent_server", "operation": operation, "session_id": session_id,
                "exception_type": type(exc).__name__, "exception_message": str(exc),
                "traceback": traceback.format_exc(), "cleanup_errors": failures,
            }, secrets),
        )
        await context.update_session_status(exc, error=error)
        if isinstance(exc, asyncio.CancelledError):
            raise
        raise ApiError(502, error.code, error.message, error.details) from exc
