from __future__ import annotations

import asyncio
import contextlib
import logging
import os
import signal
import time
from collections.abc import Callable, Coroutine
from typing import TYPE_CHECKING, Any

import mistralai.workflows as workflows
from mistralai.agents import _silence
from mistralai.vibe.harness.runtime.hosts.completion_notices import CompletionNoticePolicy
from mistralai.vibe_agents import session_workflow as wire
from mistralai.vibe_agents.sdk.app import config, deployment, preflight
from mistralai.vibe_agents.sdk.app.worker.control_plane import WorkflowSessionControlPlaneBinding
from mistralai.vibe_agents.sdk.app.worker.studio_tracing import (
    StudioRunMode,
    configure_managed_studio_tracing,
    shutdown_studio_genai_tracing,
)
from mistralai.vibe_agents.sdk.app.worker.usage_telemetry import worker_usage_telemetry
from mistralai.vibe_agents.sdk.assembly import workflow as assembly_workflow
from mistralai.workflows.core.config.config import config as workflow_config

if TYPE_CHECKING:
    from mistralai.vibe.harness.runtime.agents.policy import SubagentPolicy
    from mistralai.vibe_agents.sdk.app.worker.sandbox_lifecycle import SandboxLifecycleFactory
    from mistralai.vibe_agents.sdk.app.worker.session_binding import (
        CompletionObservationAttributesBuilder,
        WorkerCompletionMetadata,
    )
    from mistralai.vibe_agents.sdk.authoring.agent import Agent
    from mistralai.vibe_agents.sdk.authoring.contracts import Harness

logger = logging.getLogger(__name__)


def build_workflow(
    agent: Agent,
    *,
    name: str,
    harness: Harness | None = None,
    subagent_policy: SubagentPolicy | None = None,
    sandbox_lifecycle_factory: SandboxLifecycleFactory | None = None,
    completion_notice_policy: CompletionNoticePolicy = CompletionNoticePolicy.ALL,
    session_control_plane: WorkflowSessionControlPlaneBinding | None = None,
    completion_metadata: WorkerCompletionMetadata | None = None,
    completion_observation_attributes: CompletionObservationAttributesBuilder | None = None,
    sends_user_training_choice: bool = False,
) -> type:
    # `completion_metadata`, `completion_observation_attributes`: what the model calls of every Session this worker runs
    # carry (`session_binding.WorkerCompletionMetadata`); None: nothing.
    # Builds the class only: a host that runs it with `mistralai.workflows.run_worker()` owns the process's logging,
    # so nothing here sets logging up. The SDK's worker entry points do (`_silence.set_up_worker_logging()`).
    resolved_harness = agent._resolve_harness(harness)
    # The CLI already ran this in preflight; repeat it for workers started with Agent.run_worker().
    preflight.require_worker_sandbox_config(resolved_harness)
    if warning := preflight.sandbox_lifetime_warning(resolved_harness, config.get_app_settings()):
        logger.warning(warning)
    deployment.use_mistral_api_url()
    deployment.enable_default_payload_compression()
    # Every deployed worker calls the Agents API with its own credential, so when the agent serves
    # subagents each Session runs them under the policy its start input carries. A Session without one runs none.
    session_control_plane = session_control_plane or WorkflowSessionControlPlaneBinding.from_worker_credential()
    # The builder defaults to the control-plane session workflow, the only class vibe_agents can
    # dispatch to: it sends SessionWorkflowStartInput and a submit_command signal.
    return assembly_workflow.build_workflow(
        agent,
        name=name,
        harness=harness,
        subagent_policy=subagent_policy,
        session_control_plane=session_control_plane,
        sandbox_lifecycle_factory=sandbox_lifecycle_factory,
        completion_notice_policy=completion_notice_policy,
        completion_metadata=completion_metadata,
        completion_observation_attributes=completion_observation_attributes,
        sends_user_training_choice=sends_user_training_choice,
    )


def use_deployment_name(deployment_name: str) -> None:
    # Apply the deployment name to the ALREADY-LOADED config, not just the env: the workflows SDK builds
    # its global `config` at import time, so a late os.environ write would not reach
    # config.worker.deployment_name. Set the env too for any child process that re-reads it.
    os.environ["DEPLOYMENT_NAME"] = deployment_name
    workflow_config.worker.deployment_name = deployment_name


def require_albe_internal_service_name(*, acts_as_caller: bool) -> None:
    """Raise when this worker needs its name and has none.

    A worker needs its name in two cases. Both work only inside the cluster.

    - With identity headers, each Session reads its caller's settings from Albe.
    - With a binding that acts as the caller, the worker calls the Agents API's private routes.
    """
    settings = config.get_app_settings()
    if (settings.use_identity_headers or acts_as_caller) and settings.albe_internal_service_name is None:
        raise preflight.PreflightError([config.ALBE_INTERNAL_SERVICE_NAME_MISSING])


async def run_worker(
    agent: Agent,
    *,
    workflow_name: str | None = None,
    deployment_name: str | None = None,
    managed_studio_tracing: bool = True,
    sandbox_lifecycle_factory: SandboxLifecycleFactory | None = None,
    completion_notice_policy: CompletionNoticePolicy = CompletionNoticePolicy.ALL,
    session_control_plane: WorkflowSessionControlPlaneBinding | None = None,
    completion_metadata: WorkerCompletionMetadata | None = None,
    completion_observation_attributes: CompletionObservationAttributesBuilder | None = None,
    sends_user_training_choice: bool = False,
) -> None:
    # `completion_metadata`, `completion_observation_attributes`: as `build_workflow`'s, for a worker run this way.
    _silence.set_up_worker_logging()
    require_albe_internal_service_name(
        acts_as_caller=session_control_plane is not None and session_control_plane.acts_as_caller
    )
    use_deployment_name(
        deployment.validated_deployment_name(deployment_name, source="deployment_name")
        if deployment_name
        else await deployment.resolve_worker_deployment_name(agent.name)
    )
    # Build the workflow before configuring tracing: build_workflow runs use_mistral_api_url(), which
    # copies MISTRAL_API_URL onto the loaded config that the tracing exporter reads for its endpoint.
    workflow = build_workflow(
        agent,
        name=workflow_name or agent.name,
        sandbox_lifecycle_factory=sandbox_lifecycle_factory,
        completion_notice_policy=completion_notice_policy,
        session_control_plane=session_control_plane,
        completion_metadata=completion_metadata,
        completion_observation_attributes=completion_observation_attributes,
        sends_user_training_choice=sends_user_training_choice,
    )
    tracing_configured_here = managed_studio_tracing and configure_managed_studio_tracing(
        run_mode=StudioRunMode.RUN_WORKER, redaction=agent._redaction()
    )
    try:
        async with worker_usage_telemetry():
            await workflows.run_worker([workflow])
    finally:
        if tracing_configured_here:
            shutdown_studio_genai_tracing()


async def run_shared_worker() -> None:
    """Run the Agents shared worker, which serves the data-only Agents of every workspace."""
    from mistralai.vibe_agents.sdk.app.worker import runtime_metrics, session_binding  # noqa: PLC0415
    from mistralai.vibe_agents.sdk.sandbox.koyeb import register_koyeb_sandbox_activities  # noqa: PLC0415

    if issues := shared_worker_runtime_issues():
        raise SharedWorkerConfigError(issues)
    _silence.set_up_worker_logging()
    use_deployment_name(deployment.explicit_deployment_name() or wire.SHARED_WORKER_DEPLOYMENT_NAME)
    if (namespace := _identity_namespace()) is not None:
        workflow_config.temporal.namespace = namespace
    deployment.enable_default_payload_compression()
    # Which Agent asks for a managed Sandbox is only known per Session.
    register_koyeb_sandbox_activities()
    runtime_metrics.observe_koyeb_sandboxes()
    async with worker_usage_telemetry():
        await workflows.run_worker(
            [
                session_binding.build_shared_worker_workflow_class(on_behalf_of=False),
                session_binding.build_shared_worker_workflow_class(on_behalf_of=True),
            ]
        )


_STOPPING_NOTICE = b"\nStopping... Press Ctrl+C again to exit now.\n"
_INTERRUPTED_EXIT_CODE = 130
# The SIGINT and SIGTERM handlers of the run_until_interrupted calls still running in this process.
_stop_handlers: set[Callable[[int, object], None]] = set()


def _reset_stop_handlers_in_fork_child() -> None:
    # A forked child (multiprocessing, a subprocess helper) runs no worker. With the stop handlers it would ignore
    # SIGTERM, so Pool.terminate() would hang, and it would print the Ctrl+C notice.
    if signal.getsignal(signal.SIGTERM) in _stop_handlers:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
    if signal.getsignal(signal.SIGINT) in _stop_handlers:
        signal.signal(signal.SIGINT, signal.default_int_handler)


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_reset_stop_handlers_in_fork_child)


async def run_until_interrupted(main: Coroutine[Any, Any, None]) -> None:
    """Run ``main``; on the first Ctrl+C or SIGTERM, cancel it and return once its cleanup has run.

    The cancel reaches the worker as a shutdown: it stops polling and drains running activities. A later
    SIGTERM does nothing, so it cannot cut that drain; a later Ctrl+C exits the process at once with status 130.
    Python installs no SIGTERM handler, and as PID 1 in a container it would ignore the signal until SIGKILL.
    They are plain signal handlers because the worker's shutdown blocks the event loop thread.
    The SIGINT one stays installed after the first stop because `asyncio.run` and interpreter exit block again.
    Only the CLI should call this, because it replaces the process's SIGINT and SIGTERM handlers.
    """
    loop = asyncio.get_running_loop()
    task = asyncio.current_task()
    if task is None:
        raise RuntimeError("run_until_interrupted runs in an asyncio task")
    # The name of the first stop signal, and when it came.
    stopped_by: str | None = None
    stopped_at = 0.0

    def stop(signum: int) -> None:
        nonlocal stopped_by, stopped_at
        stopped_by = signal.Signals(signum).name
        stopped_at = time.monotonic()
        task.cancel()
        # Wake the loop, which may be waiting on I/O.
        loop.call_soon_threadsafe(lambda: None)

    def interrupt(signum: int, _frame: object) -> None:
        if stopped_by is not None:
            os._exit(_INTERRUPTED_EXIT_CODE)
        stop(signum)
        # A signal handler can run in the middle of a print, so it writes to the file descriptor.
        with contextlib.suppress(OSError):
            os.write(2, _STOPPING_NOTICE)

    def terminate(signum: int, _frame: object) -> None:
        if stopped_by is None:
            stop(signum)

    _stop_handlers.update((interrupt, terminate))
    previous_sigint = signal.signal(signal.SIGINT, interrupt)
    previous_sigterm = signal.signal(signal.SIGTERM, terminate)
    try:
        await main
    except asyncio.CancelledError:
        if stopped_by is None:
            raise
        task.uncancel()
        # A drain as long as the grace time cancelled the calls still running.
        logger.info("Worker stopped %.1f s after %s", time.monotonic() - stopped_at, stopped_by)
    finally:
        _stop_handlers.difference_update((interrupt, terminate))
        signal.signal(signal.SIGTERM, previous_sigterm)
        if stopped_by is None:
            signal.signal(signal.SIGINT, previous_sigint)


class SharedWorkerConfigError(Exception):
    """The process is not configured as a worker of the platform's reserved shared namespace."""

    def __init__(self, issues: list[str]) -> None:
        super().__init__("; ".join(issues))
        self.issues = issues


def shared_worker_runtime_issues() -> list[str]:
    """What prevents this process from running as the shared worker; one line per problem."""
    issues: list[str] = []
    # The reserved namespace has no API key: the worker authenticates with its service-account token, or with
    # headers that name the namespace.
    has_identity_headers = _has_identity_headers()
    if not has_identity_headers and not _has_service_token():
        issues.append(
            f"MISTRAL_API_HEADER_FILES must give the worker's service-account token as {_SERVICE_IDENTITY_HEADER}, "
            "or MISTRAL_API_HEADERS must name the reserved namespace with x-consumer-custom-id and x-workspace-id."
        )
    if not has_identity_headers and not _namespace_is_explicit():
        issues.append("TEMPORAL_NAMESPACE must be set: without identity headers, nothing names the reserved namespace.")
    if workflow_config.worker.enable_config_discovery:
        issues.append(
            "ENABLE_CONFIG_DISCOVERY must be false: the reserved namespace is set from TEMPORAL_NAMESPACE "
            "or the headers."
        )
    if not (config.SandboxProxyBootstrapSettings().url or "").strip():
        # The worker reaches Workflows on an internal URL, which does not serve the Sandbox Proxy bootstrap routes.
        issues.append(
            "AGENTS_SDK_SANDBOX_PROXY_BOOTSTRAP_URL must be set to the public Mistral API: every Sandbox Proxy "
            "bootstrap of the shared worker goes through it."
        )
    # The worker serves every workspace: an unversioned rollout would replay every running Session on new code.
    if not workflow_config.worker.versioning.enabled:
        issues.append(
            "Temporal worker versioning is off. A rollout would replay every running Session on new code; "
            "run the worker under the Temporal Worker Controller."
        )
    issues.extend(_tenant_exposure_issues())
    return issues


def caller_identity_issues() -> list[str]:
    """What prevents this worker from running each Session as its caller; one line per problem.

    A worker that serves more than one organization checks this before it starts: without it, completions would carry
    the pod's own credential and be billed, logged and flagged as the pod's organization.
    """
    settings = config.get_app_settings()
    issues: list[str] = []
    if not settings.use_identity_headers:
        # Without them, completions carry no Session identity and fall back to whatever credential the pod has.
        issues.append("AGENTS_SDK_USE_IDENTITY_HEADERS must be true: completions must run as each Session's caller.")
    if settings.albe_internal_service_name is None:
        issues.append(config.ALBE_INTERNAL_SERVICE_NAME_MISSING)
    if "albe_api_url" not in settings.model_fields_set:
        # Each Session reads its caller's training-data flags from Albe; a default URL would only show at the first
        # Session, as every customer opted out.
        issues.append("AGENTS_SDK_ALBE_API_URL (or ALBE_API_URL) must be set: each Session reads its caller.")
    key_env_var = settings.completion_gateway_api_key_env_var
    if os.environ.get(key_env_var):
        issues.append(
            f"{key_env_var} is set: the worker would send it with every completion instead of the caller's identity."
        )
    return issues


def _tenant_exposure_issues() -> list[str]:
    # A spec cannot set these, so the worker's environment sets them for every tenant's Session. A value meant
    # for another worker of the same deployment must not reach this one.
    issues = caller_identity_issues()
    sandbox = config.MistralSandboxDefaults()
    enabled = [name for name in ("privileged", "docker_daemon_enabled", "enable_mesh") if getattr(sandbox, name)]
    if enabled:
        issues.append(f"Managed sandboxes would be made with {', '.join(enabled)} for every tenant; turn it off.")
    if sandbox.pre_provisioned_sandbox_id is not None:
        issues.append("A pre-provisioned sandbox id would give every tenant the same sandbox; remove it.")
    if limit_issues := wire.shared_worker_sandbox_limit_issues(sandbox):
        # A spec that leaves a setting out gets the worker's default, so every such Session would be refused.
        issues.append(
            f"The worker's sandbox defaults are outside the shared-worker limits ({'; '.join(limit_issues)}): "
            "set each one with AGENTS_SDK_MISTRAL_SANDBOX_<SETTING>."
        )
    if config.KoyebSandboxRuntimeSettings().extra_env:
        issues.append("Extra sandbox environment would reach every tenant's sandbox, where the model runs commands.")
    return issues


_IDENTITY_HEADERS = ("x-consumer-custom-id", "x-workspace-id")
_SERVICE_IDENTITY_HEADER = "x-internal-service-token"


def _has_identity_headers() -> bool:
    headers = workflow_config.worker.mistral_api_headers or {}
    return all(headers.get(name) for name in _IDENTITY_HEADERS)


def _has_service_token() -> bool:
    return _SERVICE_IDENTITY_HEADER in (workflow_config.worker.mistral_api_header_files or {})


def _namespace_is_explicit() -> bool:
    return workflow_config.temporal.namespace != _DEFAULT_TEMPORAL_NAMESPACE


def _identity_namespace() -> str | None:
    # The Temporal namespace of a reserved namespace is its identity, as the control plane's own
    # shared worker derives it. A namespace set explicitly, for example by the Temporal Worker
    # Controller, wins.
    if _namespace_is_explicit() or not _has_identity_headers():
        return None
    headers = workflow_config.worker.mistral_api_headers or {}
    return f"{headers[_IDENTITY_HEADERS[0]]}:{headers[_IDENTITY_HEADERS[1]]}"


_DEFAULT_TEMPORAL_NAMESPACE = type(workflow_config.temporal).model_fields["namespace"].default
