import asyncio
import inspect
import os
from dataclasses import dataclass
from typing import Any, get_type_hints

import mistralai.workflows as workflows
from mistralai.workflows import workflow as _wf
from mistralai.workflows.core.config.config import (
    RESERVED_QUERY_NAMES,
    RESERVED_UPDATE_NAMES,
    PayloadEncryptionConfig,
    WorkerConfig,
    setup_default_logging,
)
from mistralai.workflows.core.config.config import config as sdk_config
from mistralai.workflows.core.logging import LogFormat, LogLevel
from mistralai.workflows.protocol.v1.workflow import DeploymentName
from pydantic import BaseModel, SecretStr, TypeAdapter

with _wf.unsafe.imports_passed_through():
    import structlog
    from env.logging import env as logging_env
    from env.mistral import env
    from env.workflows import env as workflows_env
    from mistralai.client import Mistral
    from mistralai.client.errors import MistralError
    from mistralai.client.models import (
        ScheduleDefinition,
        ScheduleInterval,
        SchedulePolicy,
    )
    from mistralai.extra.workflows.encoding.config import PayloadEncryptionConfig as ExtraPayloadEncryptionConfig
    from mistralai.extra.workflows.encoding.config import WorkflowEncodingConfig
    from mistralai.extra.workflows.encoding.helpers import configure_workflow_encoding
    from mistralai.extra.workflows.encoding.payload_encoder import PayloadEncoder
    from mistralai.workflows import ScheduleOverlapPolicy
    from utils.mistral import (
        CallerCredentials,
        CallerNotAuthenticatedError,
        caller_credentials,
        mistral_client,
        new_caller_client,
    )

_SCHEDULE_CATCHUP_SECONDS = 86400

# The worker registers its workflows a few seconds after its container starts; until it has, the
# platform 404s a schedule naming one. `converge_schedule` retries across that window.
_REGISTRATION_RETRY_ATTEMPTS = 9
_REGISTRATION_RETRY_SECONDS = 10.0
# Retries of a connection the SDK's HTTP clients could not open (refused or timed out): the first at
# once, then after 0.5 s, doubling, about a minute of waiting plus the connect timeout per attempt.
# Their first call is config discovery, which ends the worker when it cannot connect.
_CONNECT_RETRIES = 8
# The note a disabled setting pauses its schedule with: the only pause `converge_schedule` undoes.
_DISABLED_NOTE = "disabled by init"

_logger = structlog.get_logger("workflows.encryption")
_schedules_logger = structlog.get_logger("workflows.schedules")

# Assigning a config attribute skips the SDK's validation, so the name is validated here instead.
# Since 4.0.0 it may not end with `-rate-limited-<32 hex>` or `-sticky-worker-session-<32 hex>`:
# the worker derives task queues with those endings.
_DEPLOYMENT_NAME: TypeAdapter[str | None] = TypeAdapter(DeploymentName)
# A stopping worker drains running activities this long before cancelling them; below Kubernetes'
# 30 s termination grace period.
_DEFAULT_GRACEFUL_SHUTDOWN_SECONDS = 25.0

# An SDK internal, not a published contract: it can move on a version bump.
_ENTRYPOINT_MARKER = "__workflows_workflow_entrypoint"

__all__ = [
    "ScheduleTimingError",
    "WorkflowCapabilities",
    "WorkflowRun",
    "converge_schedule",
    "get_client",
    "infer_workflow_models",
    "pause_schedule_if_present",
    "payload_encryption",
    "resume_schedule_if_paused",
    "run_worker",
    "set_payload_encryption",
    "set_workflow_presentation",
    "setup_worker_logging",
    "start_workflow",
    "upsert_schedule",
    "workflow_capabilities",
]


def _read_environment_payload_encryption() -> PayloadEncryptionConfig | None:
    """The `TEMPORAL_PAYLOAD_ENCRYPTION__*` config, read afresh.

    Uncached on purpose: a reset must see the environment as it is now, not a lookup from before
    the variables were set.
    """
    encryption = WorkerConfig().temporal_payload_encryption
    if encryption is not None:
        PayloadEncoder(WorkflowEncodingConfig(payload_encryption=encryption))
        _logger.info(
            "workflow payload encryption enabled",
            mode=encryption.mode.value,
            key_rotation=encryption.secondary_key is not None,
        )
        return encryption
    _logger.info("workflow payload encryption is off")
    legacy_mode = os.environ.get("WORKFLOWS_ENCRYPTION_MODE", "").strip()
    if legacy_mode not in ("", "off"):
        _logger.warning(
            "WORKFLOWS_ENCRYPTION_MODE is no longer read, so payloads are not encrypted; set "
            "TEMPORAL_PAYLOAD_ENCRYPTION__MODE and TEMPORAL_PAYLOAD_ENCRYPTION__MAIN_KEY to encrypt them",
            workflows_encryption_mode=legacy_mode,
        )
    return None


# The validated environment snapshot. Committed when a read finds a config, or by an explicit
# `set_payload_encryption(None)` reset, so the worker config and every later resolution agree on
# one environment. A read that finds no config never latches `None`: a
# `TEMPORAL_PAYLOAD_ENCRYPTION__*` set after startup must still be seen.
_environment_snapshot: PayloadEncryptionConfig | None = None
_environment_snapshot_committed = False


def _environment_payload_encryption() -> PayloadEncryptionConfig | None:
    """The committed `TEMPORAL_PAYLOAD_ENCRYPTION__*` snapshot, read afresh until one is found.

    Until a config is committed every call re-reads the environment, so a variable set after
    startup is not silently missed; once a config is committed it is returned as is, so later
    resolutions cannot drift from the worker config.
    """
    global _environment_snapshot, _environment_snapshot_committed
    if not _environment_snapshot_committed:
        snapshot = _read_environment_payload_encryption()
        if snapshot is not None:
            _environment_snapshot = snapshot
            _environment_snapshot_committed = True
        return snapshot
    return _environment_snapshot


def _commit_environment_snapshot(snapshot: PayloadEncryptionConfig | None) -> None:
    """Commit one validated environment snapshot for the worker config and later resolutions."""
    global _environment_snapshot, _environment_snapshot_committed
    _environment_snapshot = snapshot
    _environment_snapshot_committed = True


def _clear_environment_snapshot() -> None:
    """Drop the committed snapshot: the next lookup reads the environment afresh."""
    global _environment_snapshot, _environment_snapshot_committed
    _environment_snapshot = None
    _environment_snapshot_committed = False


# Set only by ``set_payload_encryption``: the SDK also populates
# ``sdk_config.worker.temporal_payload_encryption`` from ``TEMPORAL_PAYLOAD_ENCRYPTION__*`` when
# it is imported, and the config type alone cannot tell an imported config from a programmatic one.
_programmatic_payload_encryption: PayloadEncryptionConfig | None = None

# Bumped by every committed ``set_payload_encryption``: a caller that resolved a config can tell a
# later reset apart without comparing object identity, which copies make meaningless.
_encryption_generation = 0


def payload_encryption() -> PayloadEncryptionConfig | None:
    """The payload-encryption config every participant uses: the one recorded with
    ``set_payload_encryption``, else the one ``TEMPORAL_PAYLOAD_ENCRYPTION__*`` sets, else None.

    A deep copy is returned, so a caller mutating the result cannot change what later callers
    resolve.
    """
    config = _programmatic_payload_encryption or _environment_payload_encryption()
    return config.model_copy(deep=True) if config is not None else None


# One built client per event loop and per identity: ``None`` for the app itself, else the URL of the
# gateway proxy a caller is reached through. A caller client authenticates each call with the token of
# the request in flight, so one serves every caller.
_ClientKey = tuple[asyncio.AbstractEventLoop, str | None]
_clients: dict[_ClientKey, asyncio.Task[Mistral]] = {}


def _as_worker_config(config: PayloadEncryptionConfig | ExtraPayloadEncryptionConfig) -> PayloadEncryptionConfig:
    """The worker's own config type for `config`. The worker reads ``custom_event_mode``, which only
    the worker's subclass declares, so a config built from the encoding package's
    ``PayloadEncryptionConfig`` would fail at worker start. Built field by field, without reading
    the environment: ``TEMPORAL_PAYLOAD_ENCRYPTION__*`` must not override a programmatic config."""
    if isinstance(config, PayloadEncryptionConfig):
        # A copy, not the caller's object: mutating the argument after the call must not change
        # what was recorded.
        return config.model_copy(deep=True)
    return PayloadEncryptionConfig.model_construct(
        mode=config.mode,
        main_key=config.main_key,
        secondary_key=config.secondary_key,
        custom_event_mode=None,
    )


def set_payload_encryption(config: PayloadEncryptionConfig | ExtraPayloadEncryptionConfig | None) -> None:
    """Record the payload-encryption config as a programmatic assignment.

    Both sides use a config recorded here: ``run_worker`` and the client ``get_client`` builds,
    through ``payload_encryption()``. Either ``PayloadEncryptionConfig`` is accepted (the worker's
    or the encoding package's); it is stored as the worker's type. ``None`` clears the record, so
    the environment applies again: it never turns encryption off behind a
    ``TEMPORAL_PAYLOAD_ENCRYPTION__*`` setting. Call it once at startup, before the first
    ``get_client()``: the cache of built clients is dropped, so a later ``get_client()`` uses the
    new config, but a client a caller already holds, or one a concurrent ``get_client()`` is still
    building, keeps the config it was built with. The recorded config is stored as a deep copy and
    ``payload_encryption()`` returns copies, so mutating the argument afterwards changes nothing.
    The call is atomic: the new state is resolved and validated before anything changes, so a
    failed call (an invalid environment fallback, a malformed key) leaves the record, the worker
    config and the cached clients exactly as they were. Assign ``sdk_config.worker`` directly
    instead and the assignment is indistinguishable from the one the SDK makes at import time.
    """
    global _programmatic_payload_encryption, _encryption_generation
    recorded = None if config is None else _as_worker_config(config)
    if recorded is not None:
        # Same startup validation as the environment path: a malformed or wrong-length key fails
        # here, before anything changes, rather than later in a worker or client.
        PayloadEncoder(WorkflowEncodingConfig(payload_encryption=recorded))
    # Resolved before anything changes: the environment fallback can raise (a mode without a key),
    # and a failed call must leave the record, the worker config, the snapshot and the cached
    # clients exactly as they were. The environment is therefore read through the uncached reader
    # here, and its validated snapshot is committed only once that resolution succeeded.
    resolved = recorded or _read_environment_payload_encryption()
    if resolved is not None:
        resolved = resolved.model_copy(deep=True)
    if recorded is None:
        # Commit the environment as it is at this reset: the worker config set below and every
        # later `payload_encryption()` resolve the same validated snapshot, so the two cannot
        # drift apart if the variables change afterwards.
        _commit_environment_snapshot(None if resolved is None else resolved.model_copy(deep=True))
    _programmatic_payload_encryption = recorded
    sdk_config.worker.temporal_payload_encryption = resolved
    # Bump before the clear: a `get_client()` that read the generation before this bump and
    # inserts its task after the clear sees the new generation at its guard and evicts that
    # task, so a client built with the replaced config is never kept cached for later callers.
    _encryption_generation += 1
    _clients.clear()


async def _build_client(encryption: PayloadEncryptionConfig | None, caller_url: str | None) -> Mistral:
    if caller_url is None:
        client = mistral_client(server_url=workflows_env.workflows_base_url)
    else:
        client = new_caller_client(caller_url)
    if encryption is not None:
        await configure_workflow_encoding(WorkflowEncodingConfig(payload_encryption=encryption), client=client)
    return client


def _serving_caller() -> CallerCredentials | None:
    """The caller being served, or None when the app acts as itself.

    A host installs a caller provider when a gateway puts a caller token on its requests (the Apps
    gateway: ``apps``' ``install_gateway_credentials``). The provider raises when no caller is being
    served: outside a request (a worker, a startup task), or on a request that bypassed the gateway.
    Both act as the app, as before the provider existed.
    """
    try:
        return caller_credentials()
    except CallerNotAuthenticatedError:
        return None


async def get_client() -> Mistral:
    """The Mistral client, acting for the caller being served, with payload encoding installed
    before its first use.

    While a request that carries a gateway caller token is being served, the client goes out through
    the gateway's proxy as that caller: a run it starts belongs to them, and the API module needs no
    credential of its own. Anywhere else it acts as the app (``utils.mistral.mistral_client``)
    against ``WORKFLOWS_BASE_URL``. The choice is made here, at call time: a caller client held past
    its request refuses its next call rather than spend someone else's credential.

    The SDK keeps the encoding config on the client instance, so the configured client itself is
    what is cached and reused: a fresh ``Mistral`` would carry no config and send cleartext. The
    encoding config is resolved here, at call time, and handed to the build: a
    ``set_payload_encryption`` between this call and the build's first step cannot change what
    this caller's client is built with. One interleaving the resolve and the insert evicts the
    new cache entry again, so a task is never left cached under a config it no longer resolves
    to. It is built as one task per event loop and identity, so concurrent first calls share one
    namespace lookup. A failed build is evicted, not cached, so a transient
    blip does not brick the process; it is re-raised because proceeding puts cleartext on the
    wire under ``full``.
    """
    loop = asyncio.get_running_loop()
    caller = _serving_caller()
    key: _ClientKey = (loop, None if caller is None else caller.server_url)
    if (task := _clients.get(key)) is None:
        for other in list(_clients):
            if other[0].is_closed():
                _clients.pop(other, None)
        generation = _encryption_generation
        encryption = payload_encryption()
        task = _clients[key] = loop.create_task(_build_client(encryption, key[1]))
        task.add_done_callback(lambda done: _forget_failed(key, done))
        if _encryption_generation != generation and _clients.get(key) is task:
            # A `set_payload_encryption` on another thread landed between the resolve and the
            # insert above: it bumps the generation before clearing `_clients`, so the guard sees
            # the new generation here. This caller still gets the client built with the config it
            # resolved, but the cache must not keep that task for later callers, so the next
            # `get_client()` rebuilds with the new config. The generation counter, not object
            # identity, detects it: `payload_encryption()` returns copies. pop, not del: a
            # concurrent `_clients.clear()` between the guard above and here would make del
            # raise KeyError out of `get_client()`.
            _clients.pop(key, None)
    return await asyncio.shield(task)


def _forget_failed(key: _ClientKey, task: asyncio.Task[Mistral]) -> None:
    if (task.cancelled() or task.exception() is not None) and _clients.get(key) is task:
        # pop, not del: a reset that cleared `_clients` between the guard and here must not
        # raise KeyError out of the done callback.
        _clients.pop(key, None)


def _call(**kwargs: Any) -> dict[str, Any]:
    """The kwargs for one platform call: drop what the caller left unset.

    Unset optionals are dropped because the SDK distinguishes an omitted parameter from an
    explicit ``None``, which serializes as a null the server may reject.
    """
    return {name: value for name, value in kwargs.items() if value is not None}


class ScheduleTimingError(ValueError):
    """Raised when a schedule declares neither or both of an interval and a cron expression."""


def _validated_timing(interval_seconds: int | None, cron_expressions: list[str] | None) -> None:
    if bool(interval_seconds) == bool(cron_expressions):
        raise ScheduleTimingError(
            "Provide exactly one of interval_seconds or cron_expressions. Prefer cron for a fixed "
            "time of day: an interval is anchored to the epoch, so it drifts against wall-clock time."
        )


@dataclass(frozen=True)
class WorkflowRun:
    """What starting a workflow gives back: always an id, a result only if we waited."""

    execution_id: str
    result: Any = None


@dataclass(frozen=True)
class WorkflowCapabilities:
    """The command handlers a workflow class declares, as names a caller may legitimately invoke."""

    signals: tuple[str, ...]
    queries: tuple[str, ...]
    updates: tuple[str, ...]


def workflow_capabilities(workflow_class: type) -> WorkflowCapabilities:
    """Which of signal, query and update a workflow actually answers.

    Lets a caller-facing surface publish only the commands a workflow can serve. Framework-reserved
    handlers are excluded: the reserved sets come from the SDK, so a new internal handler drops out
    of the contract on the next bump. The SDK publishes no reserved-signal set, so every declared
    signal belongs to the author. Raises the SDK's ``ValueError`` for a class never `@workflow.define`d.
    """
    definition = workflows.get_workflow_definition(workflow_class)
    return WorkflowCapabilities(
        signals=tuple(handler.name for handler in definition.signals),
        queries=tuple(handler.name for handler in definition.queries if handler.name not in RESERVED_QUERY_NAMES),
        updates=tuple(handler.name for handler in definition.updates if handler.name not in RESERVED_UPDATE_NAMES),
    )


def infer_workflow_models(workflow_class: type) -> tuple[type[BaseModel], Any | None]:
    """The request and response types a workflow's entrypoint declares.

    Here rather than in a caller because it needs ``_ENTRYPOINT_MARKER``: ``WorkflowSpec``
    publishes JSON schema, not the model classes. Raises ``ValueError`` like
    :func:`workflow_capabilities`.
    """
    entrypoint = next(
        (
            method
            for _, method in inspect.getmembers(workflow_class, predicate=inspect.isfunction)
            if getattr(method, _ENTRYPOINT_MARKER, False)
        ),
        None,
    )
    if entrypoint is None:
        raise ValueError(f"{workflow_class.__name__} has no workflow entrypoint")

    original = inspect.unwrap(entrypoint)
    hints = get_type_hints(original)
    parameters = [parameter for name, parameter in inspect.signature(original).parameters.items() if name != "self"]
    if len(parameters) != 1:
        raise ValueError(f"{workflow_class.__name__} must take exactly one entrypoint argument, not {len(parameters)}")

    request_type = hints.get(parameters[0].name)
    if not inspect.isclass(request_type) or not issubclass(request_type, BaseModel):
        raise ValueError(f"{workflow_class.__name__} entrypoint input must be a Pydantic model")

    return request_type, hints.get("return")


async def start_workflow(
    workflow_class: type,
    workflow_input: BaseModel,
    *,
    wait_for_result: bool,
    timeout_seconds: float | None = None,
    execution_id: str | None = None,
) -> WorkflowRun:
    """Start a workflow through the remote execution API.

    ``exclude_unset`` matters: the input models give optional fields defaults the SDK also
    defaults, and sending them explicitly is not the same request.

    ``execution_id`` lets a caller name the execution before it exists, which makes "authorise
    first, then start" possible. Omitted, ``_call`` drops it and the platform generates one.

    Runs go to the app's worker, ``env.workflows.deployment_name``: ``WORKFLOWS_DEPLOYMENT_NAME``,
    else ``DEPLOYMENT_NAME``.
    """
    response = await (await get_client()).workflows.execute_workflow_async(
        **_call(
            workflow_identifier=workflows.get_workflow_definition(workflow_class).name,
            execution_id=execution_id,
            input=workflow_input.model_dump(mode="json", exclude_unset=True),
            wait_for_result=wait_for_result,
            timeout_seconds=timeout_seconds,
            deployment_name=workflows_env.deployment_name,
        )
    )
    return WorkflowRun(execution_id=response.execution_id, result=getattr(response, "result", None))


def _configure_worker() -> None:
    """Point the SDK's module-level config at the app's own settings.

    The SDK reads its settings from the environment when ``mistralai.workflows`` is imported,
    which can be before ``env`` has loaded the repo-root ``.env``. Its own names differ too
    (``SERVER_URL``), so without this the worker would poll the public host whatever
    ``WORKFLOWS_BASE_URL`` says, and run under whatever key and queue the SDK happened to see.

    A config recorded through ``set_payload_encryption`` is preserved: without encryption
    environment variables the derived config is ``None``, and overwriting the recorded one with
    it would silently send payloads in cleartext. The environment applies only when no config was
    recorded.
    """
    worker = sdk_config.worker
    worker.temporal_payload_encryption = payload_encryption()
    # The agent client (and the telemetry endpoint derived from it) defaults to ``server_url`` at
    # construction, so it only follows the move when nobody set it on purpose.
    if worker.agent.mistral_client_server_url in (None, worker.server_url):
        worker.agent.mistral_client_server_url = workflows_env.workflows_base_url
    worker.server_url = workflows_env.workflows_base_url
    if env.mistral_api_key:
        sdk_config.common.mistral_api_key = SecretStr(env.mistral_api_key)
    if workflows_env.deployment_name:
        worker.deployment_name = _DEPLOYMENT_NAME.validate_python(workflows_env.deployment_name)
    # The worker owns SIGTERM and drains this long, under Kubernetes' 30 s grace period. 4.0 also
    # defaults to 25 s; pinning it keeps the drain if a later 4.x changes that default.
    # `GRACEFUL_SHUTDOWN_TIMEOUT_SECONDS` wins.
    if "graceful_shutdown_timeout_seconds" not in worker.model_fields_set:
        worker.graceful_shutdown_timeout_seconds = _DEFAULT_GRACEFUL_SHUTDOWN_SECONDS
    # Unset, a connection refused during a network blip fails at once, and under `mistral apps dev`
    # nothing restarts the worker before the next file edit. `MISTRAL_WORKFLOWS_HTTP_RETRIES` wins.
    if "retries" not in sdk_config.http.model_fields_set:
        sdk_config.http.retries = _CONNECT_RETRIES


def setup_worker_logging() -> None:
    sdk_config.common.log_level = LogLevel(logging_env.log_level)
    sdk_config.common.log_format = LogFormat(logging_env.log_format)
    setup_default_logging()


async def run_worker(workflow_classes: list[type]) -> Any:
    """Run the worker, configured from our own settings.

    The config is assigned immediately before delegating. On 4.0.0 ``workflows.run_worker``
    deep-copies the config on entry and restores it on exit, reading the settings assigned here
    in between. Config discovery is on, so it authenticates from ``common.mistral_api_key``:
    its own ``api_key`` argument applies only with discovery off. It returns once SIGTERM has
    drained the worker.
    """
    _configure_worker()
    return await workflows.run_worker(workflow_classes)


async def set_workflow_presentation(
    *,
    workflow_identifier: str,
    display_name: str,
    description: str | None = None,
    deployment_name: str | None = None,
) -> bool:
    """Converge a workflow's display name and description to the given strings; return whether it
    changed them.

    Since SDK 4.0.0 ``@workflow.define`` no longer accepts ``workflow_display_name`` or
    ``workflow_description``: the presentation is set through the API instead. Reads first and
    updates only a field that differs, so every deploy converges and an unchanged workflow costs
    one GET. A workflow its worker has not registered yet 404s; the caller retries across that
    window as ``converge_schedule`` does. ``deployment_name`` is only logged.
    """
    client = await get_client()
    workflow = await client.workflows.get_workflow_async(**_call(workflow_identifier=workflow_identifier))
    current = workflow.workflow
    changes: dict[str, str | None] = {}
    if current.display_name != display_name:
        changes["display_name"] = display_name
    if (current.description or None) != (description or None):
        changes["description"] = description
    if not changes:
        return False
    # Not `_call()`: an explicit ``None`` is the API's clearing value and must reach the update as
    # ``null``; `_call()` drops it, which would leave the description unchanged.
    await client.workflows.update_workflow_async(workflow_identifier=workflow_identifier, **changes)
    _schedules_logger.info(
        "workflow presentation set",
        workflow=workflow_identifier,
        fields=sorted(changes),
        deployment_name=deployment_name or workflows_env.deployment_name,
    )
    return True


async def pause_schedule_if_present(*, schedule_id: str, note: str) -> bool:
    """Pause an existing schedule; return False when there is nothing to pause.

    Pausing rather than deleting keeps history and allows resume. A missing schedule surfaces as a
    generic SDKError carrying a 404, not a typed not-found, so the status check is deliberate.
    """
    schedules = (await get_client()).workflows.schedules
    try:
        await schedules.pause_schedule_async(**_call(schedule_id=schedule_id, note=note))
    except MistralError as error:
        if getattr(error, "status_code", None) != 404:
            raise
        return False
    return True


async def resume_schedule_if_paused(*, schedule_id: str, note: str, paused_by: str | None = None) -> bool:
    """Resume a paused schedule; return False when it is absent, already active, or (with
    ``paused_by``) paused with another note.

    The counterpart of ``pause_schedule_if_present``, and what an enabled setting needs after
    ``upsert_schedule``, which cannot resume. It reads the schedule first so an active one is left
    alone rather than relying on how the platform answers a resume it does not need. A schedule
    deleted between the read and the resume is absent too, so the resume's 404 is False as well.
    ``paused_by`` limits it to the pause that note made, so one made by ``pause_on_failure`` or
    by hand stays.
    """
    schedules = (await get_client()).workflows.schedules
    try:
        schedule = await schedules.get_schedule_async(**_call(schedule_id=schedule_id))
        if not schedule.paused or (paused_by is not None and schedule.note != paused_by):
            return False
        await schedules.resume_schedule_async(**_call(schedule_id=schedule_id, note=note))
    except MistralError as error:
        if getattr(error, "status_code", None) != 404:
            raise
        return False
    return True


async def upsert_schedule(
    *,
    schedule_id: str,
    workflow_identifier: str,
    input: dict[str, Any],
    interval_seconds: int | None = None,
    cron_expressions: list[str] | None = None,
    pause_on_failure: bool = False,
    deployment_name: str | None = None,
    time_zone_name: str | None = None,
) -> Any:
    """Idempotently ensure a recurring workflow schedule exists and matches this config.

    Timing is exactly one of ``interval_seconds`` or ``cron_expressions``; an interval is anchored to
    the epoch and drifts. The cron reads in UTC, or in ``time_zone_name`` (an IANA name such as
    ``Europe/Paris``) when given, so a local-time schedule keeps its hour across daylight saving. Re-running on
    every deploy converges, because the
    platform resolves an existing ``schedule_id`` to an update. This cannot resume: no create or
    update model carries ``paused``, so a paused schedule stays paused until a caller resumes it
    (``resume_schedule_if_paused``).
    """
    _validated_timing(interval_seconds, cron_expressions)
    schedules = (await get_client()).workflows.schedules
    return await schedules.schedule_workflow_async(
        **_call(
            schedule=ScheduleDefinition(
                schedule_id=schedule_id,
                input=input,
                intervals=[ScheduleInterval(every=f"PT{interval_seconds}S")] if interval_seconds else [],
                cron_expressions=cron_expressions or [],
                **({"time_zone_name": time_zone_name} if time_zone_name else {}),
                policy=SchedulePolicy(
                    overlap=ScheduleOverlapPolicy.SKIP,
                    catchup_window_seconds=_SCHEDULE_CATCHUP_SECONDS,
                    pause_on_failure=pause_on_failure,
                ),
            ),
            workflow_identifier=workflow_identifier,
            deployment_name=deployment_name,
        )
    )


async def converge_schedule(
    *,
    schedule_id: str,
    workflow_identifier: str,
    enabled: bool,
    input: dict[str, Any],
    interval_seconds: int | None = None,
    cron_expressions: list[str] | None = None,
    pause_on_failure: bool = False,
    deployment_name: str | None = None,
    time_zone_name: str | None = None,
) -> None:
    """Converge one schedule to its settings: upserted when ``enabled``, paused otherwise.

    For init one-shots, which run once the worker container is up but possibly before it has
    registered the workflow: the platform's 404 for an unregistered workflow is retried a few times,
    some seconds apart, before it is raised. A schedule an earlier run paused because the setting was
    off is resumed once it is upserted, so turning the setting back on restarts it (``upsert_schedule``
    alone cannot resume); a schedule paused for any other reason (by ``pause_on_failure``, or by hand)
    stays paused.
    """
    if not enabled:
        was_present = await pause_schedule_if_present(schedule_id=schedule_id, note=_DISABLED_NOTE)
        _schedules_logger.info("schedule disabled", schedule_id=schedule_id, was_present=was_present)
        return

    for attempt in range(1, _REGISTRATION_RETRY_ATTEMPTS + 1):
        try:
            await upsert_schedule(
                schedule_id=schedule_id,
                workflow_identifier=workflow_identifier,
                input=input,
                interval_seconds=interval_seconds,
                cron_expressions=cron_expressions,
                pause_on_failure=pause_on_failure,
                deployment_name=deployment_name,
                time_zone_name=time_zone_name,
            )
            break
        except MistralError as error:
            if getattr(error, "status_code", None) != 404 or attempt == _REGISTRATION_RETRY_ATTEMPTS:
                raise
            _schedules_logger.info(
                "workflow not registered yet; waiting for the worker",
                schedule_id=schedule_id,
                workflow=workflow_identifier,
                attempt=attempt,
            )
            await asyncio.sleep(_REGISTRATION_RETRY_SECONDS)
    resumed = await resume_schedule_if_paused(schedule_id=schedule_id, note="enabled by init", paused_by=_DISABLED_NOTE)
    _schedules_logger.info(
        "schedule registered",
        schedule_id=schedule_id,
        resumed=resumed,
        workflow=workflow_identifier,
        cron=cron_expressions,
        interval_seconds=interval_seconds,
        pause_on_failure=pause_on_failure,
    )
