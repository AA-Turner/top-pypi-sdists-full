from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Callable, Collection, Mapping
from datetime import timedelta
from types import MappingProxyType
from uuid import UUID

import httpx
from pydantic import BaseModel, ConfigDict
from temporalio.api.deployment.v1 import WorkerDeploymentVersion
from temporalio.api.enums.v1 import TaskQueueType
from temporalio.api.taskqueue.v1 import TaskQueue
from temporalio.api.workflowservice.v1 import DescribeTaskQueueRequest, DescribeWorkerDeploymentVersionRequest
from temporalio.client import Client as TemporalClient
from temporalio.service import RPCError, RPCStatusCode

import mistralai.workflows as workflows
from mistralai.agents import _silence
from mistralai.client import Mistral
from mistralai.client.errors import SDKError
from mistralai.client.utils import BackoffStrategy, RetryConfig
from mistralai.vibe_agents._http import _field_error
from mistralai.vibe_agents.agents_client import AgentsClient
from mistralai.vibe_agents.agents_client.api_models import (
    AgentConfigurationRequest,
    InboundTriggerResponse,
    RegisterAgentResponse,
    SessionInputSchemas,
)
from mistralai.vibe_agents.agents_client.must_understand import must_understand_refusal
from mistralai.vibe_agents.sdk.app import code_version, config, deployment, entrypoint
from mistralai.vibe_agents.sdk.app.controller_features import (
    NO_DEFAULT_INBOUNDS_REFUSAL,
    NO_DEFAULT_OPTION,
    ControllerFeaturesUnreadableError,
    controller_feature_refusal,
    read_controller_info,
    required_controller_features,
    send_in_version_2_or_1,
    takes_agent_settings,
    version_1_stores_less,
)
from mistralai.vibe_agents.sdk.app.deploy import (
    PublishedConfig,
    declared_channels,
    declared_inbound_ids,
    published_config,
)
from mistralai.vibe_agents.sdk.app.errors import AgentProjectError
from mistralai.vibe_agents.sdk.app.loader import AgentApp, declared_session_input_schemas, declared_subagent_policy
from mistralai.vibe_agents.sdk.app.worker import runner, usage_telemetry
from mistralai.vibe_agents.sdk.app.worker.studio_tracing import (
    StudioRunMode,
    configure_managed_studio_tracing,
    shutdown_studio_genai_tracing,
)
from mistralai.vibe_agents.sdk.assembly.connectors import RunAs
from mistralai.vibe_agents.sdk.content_encryption import worker_content_key
from mistralai.vibe_agents.sdk.transport import telemetry
from mistralai.vibe_agents.session_workflow.agent_settings import AgentSettings
from mistralai.vibe_agents.session_workflow.controller_info import ControllerFeature
from mistralai.vibe_agents.session_workflow.inputs import SubagentPolicy
from mistralai.workflows.client import get_mistral_client
from mistralai.workflows.core.config.config import config as workflow_config
from mistralai.workflows.core.temporal.temporal_client import create_temporal_client
from mistralai.workflows.protocol.v1.workflow import MANAGED_K8S_CLUSTER_SENTINEL, LocationType

logger = logging.getLogger(__name__)

# Well under the client's 30s default: announce sits between the banner and `await task`, so an
# unreachable control plane would otherwise stall every startup for half a minute.
_ANNOUNCE_TIMEOUT_SECONDS = 5.0
# A registration that sends the configuration makes the control plane call the Integrations API and the
# AI Registry first, each with its own timeout. A client timeout below their sum ends a registration
# that was about to succeed, and `serve` exits without trying again.
_ANNOUNCE_WITH_CONFIGURATION_TIMEOUT_SECONDS = 30.0
_REGISTER_POLL_INTERVAL_SECONDS = 0.5
_REGISTER_POLL_TIMEOUT_SECONDS = 60.0
_DESCRIBE_VERSION_TIMEOUT = timedelta(seconds=5)
# What an older control plane refuses as unknown when a registration sends its configuration, in either version.
_CONFIGURATION_FIELDS = (
    frozenset(AgentConfigurationRequest.model_fields)
    | frozenset(AgentSettings.model_fields)
    | {"makes_own_sandbox", "code_version", "code_version_source"}
)


class RegistrationError(Exception):
    """Raised when the control plane did not register this worker's agent binding."""

    def __init__(self, detail: str, *, control_plane_url: str) -> None:
        super().__init__(detail)
        self.control_plane_url = control_plane_url


class ServeReady(BaseModel):
    """What a caller can show once the worker polls and the agent is routable."""

    model_config = ConfigDict(frozen=True)

    agent_name: str
    deployment_name: str
    # The version this worker serves; None for a managed worker, which does not register.
    agent_id: UUID | None = None
    # False when the worker serves a version the agent name does not resolve to: callers start it by agent_id.
    is_default: bool = True
    # The control plane sends the links of its environment; a managed worker does not register, so it has none.
    chat_url: str | None = None
    debug_url: str | None = None
    # The triggers of the agent's inbounds, when the control plane lists them.
    triggers: tuple[InboundTriggerResponse, ...] = ()
    # The ids of the agent's inbounds: the banner warns for each one the control plane lists no trigger for.
    declared_inbound_ids: tuple[str, ...] = ()


async def serve(
    app: AgentApp,
    name: str | None = None,
    *,
    on_ready: Callable[[ServeReady], None] | None = None,
    send_config: bool = True,
    allow_unsupported_settings: Collection[str] = (),
    non_default: bool = False,
    logs_as_worker: bool = False,
) -> None:
    """Run the agent as a self-hosted worker and register it, until cancelled.

    ``on_ready`` is called once, after the worker polls its task queue and the agent is bound.
    With ``send_config``, the registration carries the agent's configuration, as `agents deploy` sends it.
    A worker with the encryption key never sends it, as if ``send_config`` were false.
    ``allow_unsupported_settings`` names must-understand settings the control plane may drop for this run.
    With ``non_default``, the worker serves a version the agent name does not resolve to, on a task queue of its
    own: callers start it by the agent_id that ``on_ready`` reports.
    With ``logs_as_worker``, the worker logs at `LOG_LEVEL` in `LOG_FORMAT`, as a deployed worker does; the caller
    must then have imported the SDK without routing structlog (`_worker_sdk_imports`). Otherwise it prints only
    warnings and the banner.
    """
    # `--name` overrides the agent-defined name (the deployed/routable workflow name), matching deploy.
    agent_name = entrypoint.resolve_agent_name(app.name, name)
    # Check before registering, so a refused worker leaves no registered agent.
    # `acts_as_caller=False`: serve calls the Agents API with the worker's own credential.
    runner.require_albe_internal_service_name(acts_as_caller=False)
    channels = declared_channels(app.agent)
    if non_default and channels is not None:
        raise AgentProjectError(NO_DEFAULT_INBOUNDS_REFUSAL)
    if non_default and deployment.explicit_deployment_name() is not None:
        # Each version needs a queue of its own, which the control plane chooses.
        raise AgentProjectError(
            f"A non-default version runs on a deployment name the control plane chooses: unset DEPLOYMENT_NAME, or "
            f"drop {NO_DEFAULT_OPTION}."
        )
    if non_default and (not send_config or worker_content_key() is not None):
        # A restart of the same code finds its version through the configuration and code version it sends.
        raise AgentProjectError(
            f"A non-default version registers with its configuration: drop {NO_DEFAULT_OPTION}, or drop "
            "--no-send-config (a worker with AGENTS_SDK_ENCRYPTION_KEY sends none)."
        )
    if worker_content_key() is not None:
        # Its definition (instructions, skills) is Session content too: the worker runs it from its own code.
        # The Workflow build below refuses its inbounds, as for a worker the user runs.
        send_config = False
    elif not send_config and channels is not None:
        # The inbounds go with the configuration: without it, the agent would register and never get an event.
        raise AgentProjectError(
            "This agent declares inbounds (channels=), which agents serve registers with its configuration: "
            "drop --no-send-config."
        )
    if logs_as_worker:
        _silence.set_up_worker_logging()
    else:
        # A local run prints only warnings and the banner.
        _silence.show_worker_warnings()
    workflow = runner.build_workflow(app.agent, name=agent_name, harness=app.harness)
    definition = workflows.get_workflow_definition(workflow)
    assert definition is not None
    # Bind before the worker starts, so a name conflict fails before the slow startup. Temporal keeps a
    # session's tasks on the queue until the worker polls it. Registration also tells the worker its queue.
    # TODO: a worker that fails to start leaves the agent registered with no worker.
    registered = await _bind_agent(
        definition.name,
        declared_session_input_schemas(app.agent, app.harness),
        default_subagent_policy=declared_subagent_policy(app.agent),
        configuration=published_config(app) if send_config else None,
        # Hashing the project reads its files, so it runs off the event loop.
        code=await asyncio.to_thread(code_version.code_identity, app) if send_config else None,
        allow_unsupported_settings=allow_unsupported_settings,
        required_features=required_controller_features(app, non_default=non_default),
        non_default=non_default,
    )
    if registered is not None:
        deployment_name = registered.deployment_name
    else:
        deployment_name = await deployment.resolve_worker_deployment_name(definition.name)
    runner.use_deployment_name(deployment_name)
    task: asyncio.Task[None] | None = None
    try:
        configure_managed_studio_tracing(run_mode=StudioRunMode.SERVE, redaction=app.agent._redaction())
        async with usage_telemetry.worker_usage_telemetry():
            try:
                # Run detached so startup can verify this task queue's Temporal poller before showing the banner.
                task = await workflows.run_worker([workflow], detach=True)
                await _await_ready(task, definition.name, deployment_name)
                if on_ready is not None:
                    on_ready(
                        ServeReady(
                            agent_name=definition.name,
                            deployment_name=deployment_name,
                            agent_id=registered.agent_id if registered is not None else None,
                            is_default=registered.is_default if registered is not None else True,
                            chat_url=registered.chat_url if registered is not None else None,
                            debug_url=registered.console_url if registered is not None else None,
                            triggers=tuple(registered.channels.triggers)
                            if registered is not None and registered.channels is not None
                            else (),
                            declared_inbound_ids=declared_inbound_ids(channels),
                        )
                    )
                await task
            finally:
                if task is not None:
                    if not task.done():
                        task.cancel()
                    with contextlib.suppress(asyncio.CancelledError):
                        await task
    finally:
        shutdown_studio_genai_tracing()


def _workflows_client() -> Mistral:
    # The base get_mistral_client() ships without a retry policy, so a single transient transport blip
    # (ReadTimeout, connect drop, pooled-connection teardown) on a Workflows API call fails outright.
    # The agents SDK reaches that API over the public internet for serve registration, so it configures
    # connection-error retries here. Real API errors (4XX/5XX bodies, workflow status) are returned as
    # data, not retried away.
    settings = config.WorkflowsClientSettings()
    client = get_mistral_client(run_as=RunAs.DEPLOYMENT)
    client.sdk_configuration.retry_config = RetryConfig(
        strategy="backoff",
        backoff=BackoffStrategy(
            initial_interval=settings.retry_initial_interval_ms,
            max_interval=settings.retry_max_interval_ms,
            exponent=settings.retry_exponent,
            max_elapsed_time=settings.retry_max_elapsed_time_ms,
        ),
        retry_connection_errors=True,
    )
    return client


async def _await_ready(task: asyncio.Task[None], workflow_name: str, deployment_name: str) -> None:
    client = _workflows_client()
    temporal_client = await create_temporal_client(namespace=workflow_config.temporal.namespace)
    version = _worker_deployment_version()
    workflow_registered = False
    timeout = asyncio.timeout(_REGISTER_POLL_TIMEOUT_SECONDS)
    try:
        async with timeout:
            while True:
                if task.done():
                    await task
                    raise RuntimeError("serve worker exited during startup")
                try:
                    if not workflow_registered:
                        await client.workflows.get_workflow_async(workflow_identifier=workflow_name)
                        workflow_registered = True
                except SDKError as exc:
                    if exc.raw_response.status_code != httpx.codes.NOT_FOUND:
                        raise
                else:
                    task_queue = await temporal_client.workflow_service.describe_task_queue(
                        DescribeTaskQueueRequest(
                            namespace=temporal_client.namespace,
                            task_queue=TaskQueue(name=deployment_name),
                            task_queue_type=TaskQueueType.TASK_QUEUE_TYPE_WORKFLOW,
                            report_pollers=True,
                        )
                    )
                    # Temporal may list a versioned worker's poller while it refuses its polls: only the version
                    # that the first accepted poll creates shows that the worker gets tasks.
                    if any(poller.identity == temporal_client.identity for poller in task_queue.pollers) and (
                        version is None or await _version_exists(temporal_client, version)
                    ):
                        return
                await asyncio.sleep(_REGISTER_POLL_INTERVAL_SECONDS)
    except TimeoutError:
        if not timeout.expired():
            raise
        if version is not None and not await _version_exists(temporal_client, version):
            raise RuntimeError(
                f"Temporal never created worker deployment version {version.deployment_name}/{version.build_id} in "
                f"namespace {temporal_client.namespace}, so it most likely refuses this worker's polls: the namespace "
                "is at its limit of worker deployments, where each new deployment name takes one, or the deployment "
                "at its limit of versions. Keep the deployment name an earlier build of this agent used, serve without "
                "BUILD_ID, or ask the namespace's admins to delete unused worker deployments. AGENTS_SDK_DEBUG=1 may "
                "show Temporal's error."
            ) from None
        raise RuntimeError("serve worker did not start polling within the startup timeout") from None


def _worker_deployment_version() -> WorkerDeploymentVersion | None:
    # The version a versioned worker polls with, as the Workflows SDK enables versioning.
    versioning = workflow_config.worker.versioning
    if not (versioning.enabled and versioning.deployment_name and versioning.build_id):
        return None
    return WorkerDeploymentVersion(deployment_name=versioning.deployment_name, build_id=versioning.build_id)


async def _version_exists(temporal_client: TemporalClient, version: WorkerDeploymentVersion) -> bool:
    try:
        await temporal_client.workflow_service.describe_worker_deployment_version(
            DescribeWorkerDeploymentVersionRequest(namespace=temporal_client.namespace, deployment_version=version),
            # The check after the startup timeout runs outside it: a stalled front end must not hang serve.
            timeout=_DESCRIBE_VERSION_TIMEOUT,
        )
    except RPCError as exc:
        if exc.status != RPCStatusCode.NOT_FOUND:
            raise
        return False
    return True


async def _bind_agent(
    agent_name: str,
    session_input_schemas: SessionInputSchemas,
    *,
    default_subagent_policy: SubagentPolicy | None = None,
    configuration: PublishedConfig | None = None,
    code: code_version.CodeIdentity | None = None,
    allow_unsupported_settings: Collection[str] = (),
    required_features: Mapping[ControllerFeature, str] = MappingProxyType({}),
    non_default: bool = False,
) -> RegisterAgentResponse | None:
    if _is_managed_worker():
        # `agents deploy` already bound the agent. Images built before `run-worker` existed still start
        # the worker with `serve`, so this check stays until they are rebuilt.
        logger.warning(
            "`agents serve` is deprecated in a managed deployment. "
            'Change the Dockerfile CMD to ["agents", "run-worker"].'
        )
        return None
    return await _announce_agent(
        agent_name,
        session_input_schemas,
        default_subagent_policy=default_subagent_policy,
        configuration=configuration,
        code=code,
        allow_unsupported_settings=allow_unsupported_settings,
        required_features=required_features,
        non_default=non_default,
    )


def _is_managed_worker() -> bool:
    location = workflow_config.worker.deployment_location
    return location.location_type == LocationType.managed or location.k8s_cluster == MANAGED_K8S_CLUSTER_SENTINEL


async def _announce_agent(
    agent_name: str,
    session_input_schemas: SessionInputSchemas,
    *,
    default_subagent_policy: SubagentPolicy | None = None,
    configuration: PublishedConfig | None = None,
    code: code_version.CodeIdentity | None = None,
    allow_unsupported_settings: Collection[str] = (),
    required_features: Mapping[ControllerFeature, str] = MappingProxyType({}),
    non_default: bool = False,
) -> RegisterAgentResponse:
    # Self-register with the control plane so the agent becomes routable. Registration is what binds
    # a task queue to the agent name, so a worker that cannot register receives no Session, ever.
    # Failing here beats polling an unbound queue behind a banner that says the agent is serving.
    # The control plane chooses the queue, unless the operator named one in DEPLOYMENT_NAME.
    explicit_deployment_name = deployment.explicit_deployment_name()
    settings = config.ControlPlaneSettings()
    try:
        async with AgentsClient(
            base_url=settings.deploy_control_plane_url,
            api_key=settings.api_key,
            timeout_seconds=(
                _ANNOUNCE_TIMEOUT_SECONDS if configuration is None else _ANNOUNCE_WITH_CONFIGURATION_TIMEOUT_SECONDS
            ),
        ) as client:
            # Read only when it decides something: a worker that sends no configuration and needs no feature skips the
            # round trip on every start.
            controller = None
            if required_features or configuration is not None:
                try:
                    controller = await read_controller_info(
                        client,
                        required_features,
                        may_fall_back=configuration is None
                        or not version_1_stores_less(configuration["agent_settings"]),
                    )
                except ControllerFeaturesUnreadableError as exc:
                    # Nothing was sent: no registration failure for telemetry.
                    raise RegistrationError(str(exc), control_plane_url=settings.deploy_control_plane_url) from exc
            if (feature_refusal := controller_feature_refusal(controller, required_features)) is not None:
                raise RegistrationError(feature_refusal, control_plane_url=settings.deploy_control_plane_url)

            # A start that sends the configuration stores a new snapshot of it, unless it declares the
            # same configuration and code version as the agent it joins. Once an agent stores one, the
            # control plane refuses a start without it until the agent is shut down.
            async def register(sent: PublishedConfig | dict[str, object]) -> RegisterAgentResponse:
                return await client.register_agent(
                    agent_name=agent_name,
                    workflow_name=agent_name,
                    deployment_name=explicit_deployment_name,
                    session_input_schemas=session_input_schemas,
                    default_subagent_policy=default_subagent_policy,
                    allow_unsupported_settings=allow_unsupported_settings,
                    # A worker with the key declares that it runs encrypted Sessions.
                    content_encryption="partial" if worker_content_key() is not None else None,
                    non_default=non_default,
                    **sent,
                )

            if configuration is None:
                return await register({})
            # The worker runs the configuration from its code, sandbox included, so it says so with the
            # configuration it sends. A control plane that predates the code version ignores it.
            declared: dict[str, object] = {**configuration, "makes_own_sandbox": True}
            # A controller without version 2, or one that cannot store every setting in it, takes version 1.
            agent_settings = configuration["agent_settings"]
            sent_settings = agent_settings if takes_agent_settings(controller, agent_settings) else None
            if code is not None:
                declared |= {"code_version": code.version, "code_version_source": code.source}
            try:
                return await send_in_version_2_or_1(
                    lambda sent: register(declared | {"agent_settings": sent}), sent_settings
                )
            except httpx.HTTPStatusError as exc:
                # The configuration is shown with the agent, but the agent runs without it: a control
                # plane that refuses it must not keep the worker from serving. Any other failure
                # exits: the control plane may have stored it, and refuses a start without it then.
                # Inbounds come with the configuration: an agent registered without them would never get an event.
                if not _configuration_was_refused(exc) or declared.get("channels") is not None:
                    raise
                logger.warning(
                    "The control plane did not store the agent's configuration (%s). "
                    "The agent is registered without it.",
                    _error_detail(exc),
                )
                return await register({})
    except RegistrationError:
        # The controller cannot run the agent: a decision, not a failed registration.
        raise
    except httpx.HTTPStatusError as exc:
        await telemetry.agent_registration_failed(
            exc, agent_name=agent_name, workflow_name=agent_name, worker_hosting="self_hosted"
        )
        if (refusal := must_understand_refusal(exc.response)) is not None:
            raise RegistrationError(refusal.with_hint(), control_plane_url=settings.deploy_control_plane_url) from exc
        if exc.response.status_code == httpx.codes.CONFLICT:
            # A conflict has several causes, and the control plane names the one it found.
            raise RegistrationError(
                _conflict_detail(exc) or f"the name {agent_name} is already bound to another workflow or deployment",
                control_plane_url=settings.deploy_control_plane_url,
            ) from exc
        raise RegistrationError(_error_detail(exc), control_plane_url=settings.deploy_control_plane_url) from exc
    except Exception as exc:
        await telemetry.agent_registration_failed(
            exc, agent_name=agent_name, workflow_name=agent_name, worker_hosting="self_hosted"
        )
        raise RegistrationError(str(exc), control_plane_url=settings.deploy_control_plane_url) from exc


def _configuration_was_refused(exc: httpx.HTTPStatusError) -> bool:
    """Whether the control plane refused the configuration itself, so the agent can register without it.

    An older control plane refuses the configuration fields as unknown, and a newer SDK can send a value
    that a control plane does not know. Both are a 422 on a configuration field. A 5xx is no refusal:
    it is a service that storing the configuration needs, such as the AI Registry, being down, and
    the configuration the control plane already stores is still the right one.
    """
    if exc.response.status_code != httpx.codes.UNPROCESSABLE_ENTITY:
        return False
    # A must-understand refusal is the operator's decision: registering without the configuration would hide it.
    if must_understand_refusal(exc.response) is not None:
        return False
    with contextlib.suppress(Exception):
        errors = exc.response.json()["detail"]
        return bool(errors) and all(error["loc"][1] in _CONFIGURATION_FIELDS for error in errors)
    return False


def _conflict_detail(exc: httpx.HTTPStatusError) -> str | None:
    with contextlib.suppress(Exception):
        detail = exc.response.json()["detail"]
        if isinstance(detail, str) and detail:
            return detail
    return None


def _error_detail(exc: httpx.HTTPStatusError) -> str:
    # The control plane owns agent-name validation, so surface its own message (a 422 detail is a
    # list of per-field errors) instead of restating the rule here.
    with contextlib.suppress(Exception):
        detail = exc.response.json()["detail"]
        if isinstance(detail, list):
            return "; ".join(_field_error(item) for item in detail)
        return str(detail)
    return f"HTTP {exc.response.status_code}"
