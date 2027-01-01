import asyncio
import json as json_stdlib
import os
import re
import shutil
import time
from datetime import datetime, timezone
from functools import wraps
from http import HTTPStatus
from pathlib import Path
from typing import Any, Awaitable, Callable, Dict, List, Mapping, Optional, Tuple
from urllib.parse import quote
from uuid import UUID

import aiohttp
import psutil
import structlog
from ruamel.yaml import YAMLError
from sanic import Blueprint, Sanic, response
from sanic.exceptions import NotFound
from sanic.request import Request, RequestParameters
from sanic.response import ResponseStream, json
from socketio import AsyncServer

import rasa
from rasa.cli.project_templates.defaults import get_rasa_defaults
from rasa.cli.scaffold import ProjectTemplateName, scaffold_path, template_domain_path
from rasa.constants import MODEL_ARCHIVE_EXTENSION
from rasa.exceptions import ModelNotFound
from rasa.model_manager import config
from rasa.model_manager._training_leases import (
    acquire_training_leases,
    claim_lease_holder,
    ensure_free_bot_slot,
    lease_holder_error,
    rearm_lease_holders,
    record_skipped_deploy,
    release_lease_holder,
)
from rasa.model_manager.auth import policy_from_app, resolve_auth_policy
from rasa.model_manager.config import SERVER_BASE_URL
from rasa.model_manager.deployment_lease import (
    INVALID_LEASE_HOLDER_MESSAGE,
    LEASE_HOLDER_FIELD,
    Lease,
    is_valid_lease_holder,
)
from rasa.model_manager.deployment_metadata import (
    AGENT_FIELD,
    COMMIT_FIELD,
    KIND_FIELD,
    DeploymentMetadata,
    InvalidDeploymentMetadataError,
    parse_deployment_metadata,
)
from rasa.model_manager.lease_service import (
    LeaseNotAllowedError,
    acquire_lease,
    complete_lease_handovers,
    expire_leases,
    release_lease,
)
from rasa.model_manager.route_auth import requires_studio_auth
from rasa.model_manager.runner_service import (
    BotSession,
    BotSessionStatus,
    bot_path,
    fetch_remote_model_to_dir,
    fetch_size_of_remote_model,
    run_bot,
    run_bot_from_raw_configs,
    terminate_bot,
    update_bot_status,
)
from rasa.model_manager.socket_bridge import create_bridge_server
from rasa.model_manager.trainer_service import (
    TrainingSession,
    TrainingSessionStatus,
    cache_for_assistant_path,
    run_training,
    terminate_training,
    train_path,
    update_training_status,
)
from rasa.model_manager.utils import (
    get_logs_content,
    logs_base_path,
    logs_path,
    models_base_path,
)
from rasa.model_manager.warm_rasa_process import (
    initialize_warm_rasa_process,
    shutdown_warm_rasa_processes,
)
from rasa.server import ErrorResponse
from rasa.shared.exceptions import InvalidConfigException
from rasa.shared.utils.yaml import dump_obj_as_yaml_to_string
from rasa.studio.upload import build_calm_import_parts
from rasa.utils.io import InvalidPathException, subpath

structlogger = structlog.get_logger()

_BOT_NOT_FOUND_MESSAGE = "Bot not found"
_NO_LEASE_HOLDER_LEFT_MESSAGE = (
    "Not deployed: the Copilot session that requested it moved to a newer "
    "commit or ended."
)
_BOT_START_FAILED_MESSAGE = "Deployment failed: the bot could not be started."

# Studio is deployed separately from the model service, so a Studio build that
# still sends the pre-rename template ids must keep working.
_LEGACY_PROJECT_TEMPLATE_NAMES = {
    "default": ProjectTemplateName.CALM_DEFAULT.value,
    "basic": ProjectTemplateName.CALM_BASIC.value,
    "tutorial": ProjectTemplateName.CALM_TUTORIAL.value,
}

# A simple in-memory store for training sessions and running bots
trainings: Dict[str, TrainingSession] = {}
running_bots: Dict[str, BotSession] = {}


def prepare_working_directories() -> None:
    """Make sure all required directories exist."""
    os.makedirs(logs_base_path(), exist_ok=True)
    os.makedirs(models_base_path(), exist_ok=True)


def cleanup_training_processes() -> None:
    """Terminate all running training processes."""
    structlogger.debug("model_trainer.cleanup_processes.started")
    running = list(trainings.values())
    for training in running:
        terminate_training(training)


def cleanup_bot_processes() -> None:
    """Terminate all running bot processes."""
    structlogger.debug("model_runner.cleanup_processes.started")
    running = list(running_bots.values())
    for bot in running:
        terminate_bot(bot)


def _auto_deploy_bot(training: TrainingSession) -> None:
    """Start a bot for a training session that completed with deploy=True.

    Each lease holder waiting on the training leases the deployment. A
    training whose holders all moved to a newer one is not deployed.
    """
    deployment_id = training.training_id
    if training.superseded and not training.lease_holders:
        record_skipped_deploy(
            training,
            "model_api.auto_deploy.skipped_superseded",
            _NO_LEASE_HOLDER_LEFT_MESSAGE,
        )
        return
    existing_bot = running_bots.get(deployment_id)
    if existing_bot is not None:
        if existing_bot.status != BotSessionStatus.STOPPED:
            structlogger.warning(
                "model_api.auto_deploy.skipped_already_exists",
                deployment_id=deployment_id,
            )
            acquire_training_leases(running_bots, existing_bot, training)
            return
        del running_bots[deployment_id]
        structlogger.info(
            "model_api.auto_deploy.redeploying_stopped_bot",
            deployment_id=deployment_id,
        )

    if not ensure_free_bot_slot(running_bots, training):
        return

    try:
        bot_session = run_bot_from_raw_configs(
            deployment_id,
            training.model_name,
            training.base_url,
            training.zip_bot_configs or {},
        )
        bot_session.assistant_id = training.assistant_id
        bot_session.deployment_metadata = training.deployment_metadata
        running_bots[deployment_id] = bot_session
        acquire_training_leases(running_bots, bot_session, training)
        structlogger.info("model_api.auto_deploy.started", deployment_id=deployment_id)
    except Exception as e:
        structlogger.error(
            "model_api.auto_deploy.failed",
            deployment_id=deployment_id,
            error=str(e),
        )
        training.auto_deploy_error = _BOT_START_FAILED_MESSAGE


async def _stream_bot_statuses(
    resp: ResponseStream, bot: BotSession, deployment_id: str
) -> None:
    """Stream bot deployment status events until the bot reaches a terminal state."""
    bot_terminal_statuses = {BotSessionStatus.RUNNING, BotSessionStatus.STOPPED}
    last_status: Optional[str] = None
    keepalive_counter = 0
    while True:
        current_status = bot.status
        is_terminal = current_status in bot_terminal_statuses
        if current_status != last_status:
            payload: Dict[str, Any] = {
                "deployment_id": deployment_id,
                "status": current_status,
                "url": bot.url,
                "returncode": bot.returncode,
                **_deployment_metadata_payload(bot),
                **_started_at_payload(bot),
            }
            deployment_error = _deployment_error_from_bot(bot)
            if deployment_error is not None:
                payload["error"] = deployment_error
            if is_terminal:
                payload["logs"] = get_logs_content(bot.log_id)
            await resp.write(f"data: {json_stdlib.dumps(payload)}\n\n")
            last_status = current_status
        if is_terminal:
            break
        await asyncio.sleep(0.5)
        keepalive_counter += 1
        if keepalive_counter % 30 == 0:
            await resp.write(": keepalive\n\n")


def _deployment_error_from_bot(bot: BotSession) -> Optional[str]:
    """Return a deployment error string when the bot session recorded one."""
    error = getattr(bot, "error", None)
    if isinstance(error, str):
        return error
    return None


def _bot_status_json_payload(bot: BotSession, deployment_id: str) -> Dict[str, Any]:
    """Build the JSON payload for a bot deployment status response."""
    payload: Dict[str, Any] = {
        "deployment_id": deployment_id,
        "status": bot.status,
        "returncode": bot.returncode,
        "url": bot.url,
        "logs": get_logs_content(bot.log_id),
        **_deployment_metadata_payload(bot),
        **_started_at_payload(bot),
        _LEASES_FIELD: _leases_payload(bot),
    }
    deployment_error = _deployment_error_from_bot(bot)
    if deployment_error is not None:
        payload["error"] = deployment_error
    return payload


_PROJECT_FIELD = "project"
_LEASES_FIELD = "leases"
_STARTED_AT_FIELD = "started_at"


def _deployment_metadata_payload(deployment: BotSession) -> Dict[str, Any]:
    """Return the agent, commit, kind and project recorded on a deployment."""
    metadata = deployment.deployment_metadata
    return {
        AGENT_FIELD: metadata.agent,
        COMMIT_FIELD: metadata.commit,
        KIND_FIELD: metadata.kind,
        _PROJECT_FIELD: deployment.assistant_id,
    }


def _started_at_payload(deployment: BotSession) -> Dict[str, str]:
    """Return when the deployment's current process started, in ISO 8601 UTC.

    A redeploy of a stopped deployment reuses its id but starts a new process,
    so clients compare this value to tell two runs of one id apart.
    """
    return {_STARTED_AT_FIELD: deployment.started_at.isoformat()}


def _leases_payload(deployment: BotSession) -> List[Dict[str, str]]:
    """Return the holder and expiry of each lease on a deployment."""
    return [
        _lease_payload(lease)
        for lease in sorted(deployment.leases.values(), key=lambda lease: lease.holder)
    ]


def _lease_payload(lease: Lease) -> Dict[str, str]:
    """Return the holder and expiry of a lease."""
    return {"holder": lease.holder, "expires_at": lease.expires_at.isoformat()}


def _deployment_matches_filters(
    deployment: BotSession,
    metadata_filter: Optional[DeploymentMetadata],
    project: Optional[str],
) -> bool:
    """Check a deployment against the ``GET /bot`` query filters.

    Every filter that is set must match. A deployment that has no value for a
    filtered field never matches it.

    Args:
        deployment: The deployment to check.
        metadata_filter: The ``agent`` and ``kind`` to match, if any were set.
        project: The ``assistant_id`` to match, if one was set.

    Returns:
        Whether the deployment passes every filter that is set.
    """
    if project and deployment.assistant_id != project:
        return False
    if metadata_filter is None:
        return True
    metadata = deployment.deployment_metadata
    if metadata_filter.agent is not None and metadata.agent != metadata_filter.agent:
        return False
    return metadata_filter.kind is None or metadata.kind == metadata_filter.kind


_BOT_DATA_FETCH_TIMEOUT = aiohttp.ClientTimeout(total=10, sock_connect=2, sock_read=8)
# A webhook turn waits for the bot's LLM calls, so it gets far longer than the
# metadata fetches above. The eval client gives up on a turn after 30s.
_FORWARDED_BOT_REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=60, sock_connect=2)
_FORWARDED_STATUS_FIELDS = ("engine_version", "model_id")
_BOT_BUSY_MESSAGE = (
    "Too many requests are being forwarded to this deployment. Retry shortly."
)
_INVALID_WEBHOOK_PAYLOAD_MESSAGE = (
    "Expected a JSON object with a string 'sender', a string 'message' and an "
    "optional object 'metadata'."
)
_INVALID_TRACKER_EVENTS_MESSAGE = "Only a non-empty list of slot events is accepted."

_forwarded_request_slots: Dict[str, asyncio.Semaphore] = {}

_BOT_SUBPROCESS_ORIGIN_TEMPLATE = "http://localhost:{port}"
_CONVERSATION_ID_SEGMENT_PATTERN = re.compile(r"[A-Za-z0-9._~:@+-]{1,255}")
_INVALID_CONVERSATION_ID_MESSAGE = "Invalid conversation id"


def _get_running_bot(deployment_id: str) -> Optional[BotSession]:
    """Return the running bot session for ``deployment_id``, if one exists."""
    bot = running_bots.get(deployment_id)
    if bot is None or bot.status != BotSessionStatus.RUNNING:
        return None
    return bot


def _bot_subprocess_url(bot: BotSession, path: str) -> str:
    """Return the loopback URL of ``path`` on the bot subprocess."""
    encoded_path = "/".join(quote(segment, safe="") for segment in path.split("/"))
    origin = _BOT_SUBPROCESS_ORIGIN_TEMPLATE.format(port=bot.port)
    return f"{origin}/{encoded_path}"


async def _fetch_bot_endpoint(
    bot: BotSession,
    path: str,
    failed_log_key: str,
    params: Optional[Dict[str, str]] = None,
) -> Tuple[int, Dict[str, Any] | str]:
    """Fetch an endpoint from the bot subprocess."""
    endpoint_url = _bot_subprocess_url(bot, path)
    try:
        async with aiohttp.ClientSession(timeout=_BOT_DATA_FETCH_TIMEOUT) as session:
            async with session.get(endpoint_url, params=params) as resp:
                if resp.content_type and "json" in resp.content_type:
                    body: Dict[str, Any] | str = await resp.json()
                else:
                    body = await resp.text()
                return resp.status, body
    except aiohttp.ClientError:
        structlogger.error(
            failed_log_key,
            deployment_id=bot.deployment_id,
        )
        return HTTPStatus.BAD_GATEWAY, {"message": "Bot unreachable"}


async def _fetch_bot_data(bot: BotSession) -> Tuple[int, Dict[str, Any] | str]:
    """Fetch bot flows/domain JSON from the bot subprocess internal /data endpoint."""
    return await _fetch_bot_endpoint(
        bot,
        "data",
        "model_api.bot_data.fetch_failed",
    )


def _allowlisted_tracker_query_params(request: Request) -> Optional[Dict[str, str]]:
    """Return allowlisted tracker query params to forward to the bot subprocess."""
    if "start_session" not in request.args:
        return None
    return {"start_session": request.args.get("start_session")}


def _is_safe_conversation_id(conversation_id: str) -> bool:
    """Return whether every path segment of a conversation id is allowlisted."""
    return all(
        segment not in {".", ".."}
        and _CONVERSATION_ID_SEGMENT_PATTERN.fullmatch(segment)
        for segment in conversation_id.split("/")
    )


def _conversation_path(conversation_id: str, suffix: str) -> Optional[str]:
    """Return ``conversations/<id>/<suffix>``, or None if the id is unsafe."""
    if not _is_safe_conversation_id(conversation_id):
        return None
    return f"conversations/{conversation_id}/{suffix}"


def _tracker_path_for_conversation(conversation_id: str) -> Optional[str]:
    """Return the bot tracker path for a conversation id, or None if invalid."""
    return _conversation_path(conversation_id, "tracker")


async def _fetch_bot_tracker(
    bot: BotSession,
    tracker_path: str,
    params: Optional[Dict[str, str]] = None,
) -> Tuple[int, Dict[str, Any] | str]:
    """Fetch a conversation tracker from the bot subprocess."""
    return await _fetch_bot_endpoint(
        bot,
        tracker_path,
        "model_api.bot_tracker.fetch_failed",
        params=params,
    )


def _bot_proxy_response(
    status: int, body: Dict[str, Any] | str
) -> response.HTTPResponse:
    """Return a bot subprocess response to the proxy caller."""
    if status == HTTPStatus.BAD_GATEWAY:
        return json(body, status=HTTPStatus.BAD_GATEWAY)
    if isinstance(body, dict):
        return json(body, status=status)
    return response.text(body, status=status)


def _forwarded_request_slot(deployment_id: str) -> asyncio.Semaphore:
    """Return the semaphore capping concurrent forwarded requests to one bot.

    Entries for bots that are gone are pruned whenever a new one is created,
    so the map stays bounded by the number of running bots.
    """
    slot = _forwarded_request_slots.get(deployment_id)
    if slot is None:
        for stale_id in set(_forwarded_request_slots) - set(running_bots):
            del _forwarded_request_slots[stale_id]
        slot = asyncio.Semaphore(int(config.MAX_FORWARDED_REQUESTS_PER_BOT))
        _forwarded_request_slots[deployment_id] = slot
    return slot


async def _forward_to_running_bot(
    deployment_id: str,
    forward: Callable[[BotSession], Awaitable[response.HTTPResponse]],
) -> response.HTTPResponse:
    """Run ``forward`` against a running bot within its concurrency slot.

    Each forwarded request counts as activity, so a bot under evaluation is not
    picked by ``evict_oldest_inactive_bot`` mid-run (only socket traffic
    refreshed ``last_active_at`` before).
    """
    bot = _get_running_bot(deployment_id)
    if bot is None:
        return json({"message": _BOT_NOT_FOUND_MESSAGE}, status=HTTPStatus.NOT_FOUND)

    slot = _forwarded_request_slot(deployment_id)
    if slot.locked():
        return json({"message": _BOT_BUSY_MESSAGE}, status=HTTPStatus.TOO_MANY_REQUESTS)

    async with slot:
        bot.last_active_at = datetime.now(timezone.utc)
        return await forward(bot)


async def _forward_raw_to_bot(
    bot: BotSession,
    method: str,
    path: str,
    *,
    json_body: Any = None,
    params: Optional[Dict[str, str]] = None,
) -> response.HTTPResponse:
    """Forward a request to the bot subprocess and relay its body unchanged.

    The body is relayed byte for byte with its content type, so an NDJSON
    ``stream=true`` webhook reply still parses as NDJSON on the caller's side.
    It is buffered rather than streamed: the concurrency slot must cover the
    whole exchange and must never leak when the caller disconnects.
    """
    endpoint_url = _bot_subprocess_url(bot, path)
    try:
        async with aiohttp.ClientSession(
            timeout=_FORWARDED_BOT_REQUEST_TIMEOUT
        ) as session:
            async with session.request(
                method, endpoint_url, json=json_body, params=params
            ) as upstream:
                body = await upstream.read()
                return response.raw(
                    body, status=upstream.status, content_type=upstream.content_type
                )
    except (aiohttp.ClientError, asyncio.TimeoutError):
        structlogger.error(
            "model_api.bot_forward.failed",
            deployment_id=bot.deployment_id,
            path=path.split("/", 1)[0],
        )
        return json({"message": "Bot unreachable"}, status=HTTPStatus.BAD_GATEWAY)


def _forwarded_status_payload(body: Dict[str, Any] | str) -> Dict[str, Any] | str:
    """Keep only the fields an evaluation reads from ``/status``.

    The full payload also exposes the model file path on disk and the worker
    pid, which callers have no use for.
    """
    if not isinstance(body, dict):
        return body
    return {key: body[key] for key in _FORWARDED_STATUS_FIELDS if key in body}


def _simulated_message_payload(body: Any) -> Optional[Dict[str, Any]]:
    """Return a REST webhook payload rebuilt from allowlisted fields only.

    Returns None when the sender id is unsafe or a field has the wrong type.
    """
    if not isinstance(body, dict):
        return None
    sender = body.get("sender")
    message = body.get("message")
    metadata = body.get("metadata")
    if not isinstance(sender, str) or not _is_safe_conversation_id(sender):
        return None
    if not isinstance(message, str):
        return None
    if metadata is not None and not isinstance(metadata, dict):
        return None

    payload: Dict[str, Any] = {"sender": sender, "message": message}
    if metadata is not None:
        payload["metadata"] = metadata
    return payload


def _slot_events_payload(body: Any) -> Optional[List[Dict[str, Any]]]:
    """Return the slot events to forward, or None if anything else was sent.

    Only ``slot`` events are accepted: that is all an evaluation needs to set
    initial slots, and refusing every other type keeps this write route from
    injecting arbitrary events into a tracker.
    """
    if not isinstance(body, list) or not body:
        return None
    events = []
    for event in body:
        if not isinstance(event, dict) or event.get("event") != "slot":
            return None
        name = event.get("name")
        if not isinstance(name, str) or not name:
            return None
        events.append({"event": "slot", "name": name, "value": event.get("value")})
    return events


def _allowlisted_webhook_query_params(request: Request) -> Optional[Dict[str, str]]:
    """Return the webhook's ``stream`` flag when it is a valid boolean string."""
    stream = request.args.get("stream")
    if stream not in {"true", "false"}:
        return None
    return {"stream": stream}


def update_status_of_all_trainings() -> None:
    """Update the status of all training processes."""
    running = list(trainings.values())
    for training in running:
        update_training_status(training)
        if (
            training.status == TrainingSessionStatus.DONE
            and training.deploy
            and not training.deploy_attempted
        ):
            _auto_deploy_bot(training)
            training.deploy_attempted = True


async def update_status_of_all_bots() -> None:
    """Update the status of all bot processes."""
    # we need to get the values first, because (since we are async and waiting
    # within the loop) some other job on the asyncio loop could change the dict
    # (adding or removing). python doesn't like if you change the size of a dict
    # while iterating over it and will raise a RuntimeError. so we get the values
    # first and iterate over them to avoid that.
    running = list(running_bots.values())
    for bot in running:
        await update_bot_status(bot)
    complete_lease_handovers(running_bots)


def base_server_url(request: Request) -> str:
    """Return the base URL of the server."""
    if SERVER_BASE_URL:
        return SERVER_BASE_URL.rstrip("/")
    else:
        return f"{request.scheme}://{request.host}/{config.DEFAULT_SERVER_PATH_PREFIX}"


_LEASE_SWEEP_INTERVAL_SECONDS = 5.0


def _expire_leases_if_due(last_sweep_at: float, now: float) -> float:
    """Expire leases if the last sweep is at least the sweep interval ago.

    Returns the monotonic time of the most recent sweep.
    """
    if now - last_sweep_at < _LEASE_SWEEP_INTERVAL_SECONDS:
        return last_sweep_at
    expire_leases(running_bots)
    return now


async def continuously_update_process_status() -> None:
    """Regularly Update the status of all training and bot processes."""
    structlogger.debug("model_api.update_process_status.started")
    last_lease_sweep_at = time.monotonic()

    while True:
        try:
            update_status_of_all_trainings()
            await update_status_of_all_bots()
            last_lease_sweep_at = _expire_leases_if_due(
                last_lease_sweep_at, time.monotonic()
            )
        except asyncio.exceptions.CancelledError:
            structlogger.debug("model_api.update_process_status.cancelled")
            break
        except Exception as e:
            structlogger.error("model_api.update_process_status.error", error=str(e))
        finally:
            await asyncio.sleep(0.1)


def _parse_canonical_uuid(value: str) -> Optional[str]:
    """Return a canonical UUID string if the value is valid."""
    try:
        canonical_value = str(UUID(value))
    except ValueError:
        return None
    return canonical_value if canonical_value == value else None


def _cleanup_local_project_resources(project_id: str) -> None:
    """Remove in-memory sessions and local artifacts for a project."""
    project_resource_prefix = f"{project_id}-"
    matching_trainings = [
        (training_key, training)
        for training_key, training in trainings.items()
        if training.assistant_id == project_id
    ]
    training_ids = {training.training_id for _, training in matching_trainings}
    model_names = {
        training.model_name for _, training in matching_trainings if training.model_name
    }
    log_ids = {training.log_id for _, training in matching_trainings}

    matching_bots = [
        (bot_key, bot)
        for bot_key, bot in running_bots.items()
        if bot.deployment_id in training_ids
        or bot.deployment_id.startswith(project_resource_prefix)
    ]
    deployment_ids = {bot.deployment_id for _, bot in matching_bots}
    log_ids.update(bot.log_id for _, bot in matching_bots)

    for training_key, training in matching_trainings:
        terminate_training(training)
        trainings.pop(training_key, None)

    for bot_key, bot in matching_bots:
        terminate_bot(bot)
        running_bots.pop(bot_key, None)

    _remove_local_path(Path(cache_for_assistant_path(project_id)))
    for training_id in training_ids:
        _remove_local_path(Path(train_path(training_id)))
    for model_name in model_names:
        model_file_name = f"{model_name}.{MODEL_ARCHIVE_EXTENSION}"
        _remove_local_path(Path(subpath(models_base_path(), model_file_name)))
    for deployment_id in deployment_ids:
        _remove_local_path(Path(bot_path(deployment_id)))
    for log_id in log_ids:
        _remove_local_path(Path(logs_path(log_id)))

    _remove_prefixed_children(
        Path(subpath(config.SERVER_BASE_WORKING_DIRECTORY, "trainings")),
        project_resource_prefix,
    )
    _remove_prefixed_children(Path(models_base_path()), project_resource_prefix)
    _remove_prefixed_children(
        Path(subpath(config.SERVER_BASE_WORKING_DIRECTORY, "bots")),
        project_resource_prefix,
    )


def _remove_prefixed_children(directory: Path, prefix: str) -> None:
    """Remove direct children whose names start with a validated prefix."""
    try:
        matching_children = [
            child for child in directory.iterdir() if child.name.startswith(prefix)
        ]
    except FileNotFoundError:
        return

    for child in matching_children:
        _remove_local_path(child)


def _remove_local_path(path: Path) -> None:
    """Remove a local file, symlink, or directory if it exists."""
    try:
        if path.is_symlink() or not path.is_dir():
            path.unlink(missing_ok=True)
        else:
            shutil.rmtree(path)
    except FileNotFoundError:
        pass


def service_health(request: Request) -> response.HTTPResponse:
    """Liveness endpoint, served at the prefix (`/health`) and at the root (`/`).

    Unauthenticated by design (deployment healthchecks). Keep the body free of
    bot/training identifiers and internal URLs — the full listings live behind
    the authenticated GET /bot and GET /training.
    """
    return json({"status": "ok"})


def internal_blueprint() -> Blueprint:
    """Create a blueprint for the REST API of the model service.

    In the Studio 1.x layout this blueprint is registered at the root and is
    reachable only inside the cluster. In the Studio 2.x layout it is
    registered under the URL prefix, behind the ingress.
    """
    bp = Blueprint("model_api_internal")

    @bp.before_server_stop
    async def cleanup_processes(app: Sanic, loop: asyncio.AbstractEventLoop) -> None:
        """Terminate all running processes before the server stops."""
        structlogger.debug("model_api.cleanup_processes.started")
        cleanup_training_processes()
        cleanup_bot_processes()
        shutdown_warm_rasa_processes()

    @bp.after_server_start
    async def create_warm_rasa_processes(
        app: Sanic, loop: asyncio.AbstractEventLoop
    ) -> None:
        """Create warm Rasa processes to speed up future training and bot runs."""
        structlogger.debug("model_api.create_warm_rasa_processes.started")
        initialize_warm_rasa_process()

    @bp.after_server_start
    async def attach_auth_policy(app: Sanic, loop: asyncio.AbstractEventLoop) -> None:
        if policy_from_app(app) is not None:
            return  # tests may pre-attach a stub policy
        policy = resolve_auth_policy(
            config.STUDIO_AUTH_URL,
            config.KEYCLOAK_URL,
            config.studio_token_issuer(),
            config.studio_jwks_url(),
        )
        if policy is None:
            structlogger.error(
                "model_api.auth.not_configured",
                event_info=(
                    "Set STUDIO_AUTH_URL, or KEYCLOAK_URL alone for Studio 1.x. "
                    "All protected endpoints will return 503 and socket "
                    "connections will be refused until then."
                ),
            )
            return
        app.ctx.auth_policy = policy

    @bp.before_server_stop
    async def close_auth_policy(app: Sanic, loop: asyncio.AbstractEventLoop) -> None:
        policy = policy_from_app(app)
        if policy is None:
            return
        # Visits both slots: in studio mode the REST bridge and the socket slot
        # both close the session check, whose close() is idempotent.
        for verifier in (policy.rest_verifier, policy.socket_verifier):
            if verifier is not None:
                await verifier.close()

    def limit_parallel_training_requests() -> Callable[[Callable], Callable[..., Any]]:
        """Limit the number of parallel training requests."""

        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated(*args: Any, **kwargs: Any) -> Any:
                running_requests = len(
                    [
                        training
                        for training in trainings.values()
                        if training.status == TrainingSessionStatus.RUNNING
                        and training.process.poll() is None
                    ]
                )

                if running_requests >= int(config.MAX_PARALLEL_TRAININGS):
                    return response.json(
                        {
                            "message": f"Too many parallel training requests, above "
                            f"the limit of {config.MAX_PARALLEL_TRAININGS}. "
                            f"Retry later, or raise the limit with the "
                            f"MAX_PARALLEL_TRAININGS environment variable "
                            f"if the server has the memory and CPU for more."
                        },
                        status=HTTPStatus.TOO_MANY_REQUESTS,
                    )
                return f(*args, **kwargs)

            return decorated

        return decorator

    def limit_parallel_bot_runs() -> Callable[[Callable], Callable[..., Any]]:
        """Limit the number of parallel training requests."""

        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated(*args: Any, **kwargs: Any) -> Any:
                running_requests = len(
                    [
                        bot
                        for bot in running_bots.values()
                        if bot.status
                        in {BotSessionStatus.RUNNING, BotSessionStatus.QUEUED}
                    ]
                )

                if running_requests >= int(config.MAX_PARALLEL_BOT_RUNS):
                    return response.json(
                        {
                            "message": f"Too many parallel bot runs, above "
                            f"the limit of {config.MAX_PARALLEL_BOT_RUNS}. "
                            f"Retry later, or raise the limit with the "
                            f"MAX_PARALLEL_BOT_RUNS environment variable "
                            f"if the server has the memory and CPU for more."
                        },
                        status=HTTPStatus.TOO_MANY_REQUESTS,
                    )

                return f(*args, **kwargs)

            return decorated

        return decorator

    def ensure_minimum_disk_space() -> Callable[[Callable], Callable[..., Any]]:
        """Ensure that there is enough disk space before starting a new process."""
        min_required_disk_space = 1024 * 1024 * config.MIN_REQUIRED_DISCSPACE_MB

        def decorator(f: Callable) -> Callable:
            @wraps(f)
            def decorated(*args: Any, **kwargs: Any) -> Any:
                if os.path.exists(config.SERVER_BASE_WORKING_DIRECTORY):
                    free_space_bytes = psutil.disk_usage(
                        config.SERVER_BASE_WORKING_DIRECTORY
                    ).free
                    structlogger.debug(
                        "model_api.storage.available_disk_space",
                        available_space_mb=free_space_bytes / 1024 / 1024,
                    )

                    if free_space_bytes < min_required_disk_space:
                        return response.json(
                            {
                                "message": (
                                    f"Less than {config.MIN_REQUIRED_DISCSPACE_MB} MB "
                                    f"of free disk space available. "
                                    f"Please free up some space on the model service."
                                )
                            },
                            status=HTTPStatus.INSUFFICIENT_STORAGE,
                        )

                return f(*args, **kwargs)

            return decorated

        return decorator

    # The builder relays Studio's relay token to these for evals, training,
    # deploys and lease renewal.
    relay_audiences = (config.STUDIO_RELAY_TOKEN_AUDIENCE,)

    @bp.delete("/projects/<project_id>")
    @requires_studio_auth()
    async def cleanup_project_resources(
        request: Request, project_id: str
    ) -> response.HTTPResponse:
        """Remove a project's model-service sessions and local artifacts."""
        canonical_project_id = _parse_canonical_uuid(project_id)
        if canonical_project_id is None:
            return json(
                {"message": "Project id must be a canonical UUID"},
                status=HTTPStatus.BAD_REQUEST,
            )

        _cleanup_local_project_resources(canonical_project_id)
        return response.empty(status=HTTPStatus.NO_CONTENT)

    @bp.get("/training")
    @requires_studio_auth()
    async def get_training_list(request: Request) -> response.HTTPResponse:
        """Return a list of all training sessions for an assistant."""
        assistant_id = request.args.get("assistant_id")
        sessions = [
            {
                "training_id": session.training_id,
                "assistant_id": session.assistant_id,
                "client_id": session.client_id,
                "progress": session.progress,
                "status": session.status,
                "model_name": session.model_name,
                "runtime_metadata": None,
            }
            for session in trainings.values()
            if session.assistant_id == assistant_id
        ]
        return json({"training_sessions": sessions, "total_number": len(sessions)})

    @bp.post("/training")
    @requires_studio_auth(relay_audiences)
    @limit_parallel_training_requests()
    @ensure_minimum_disk_space()
    async def start_training(request: Request) -> response.HTTPResponse:
        """Start a new training session.

        Accepts either ``multipart/form-data`` with a ``zip`` file field and
        ``id`` / ``assistant_id`` / ``client_id`` form fields, or the JSON body
        with a ``bot_config.data`` payload as base64-encoded files.

        Both shapes accept optional ``agent`` / ``commit`` / ``kind`` fields.
        They are stored on the training and copied to the deployment that a
        ``deploy=true`` training starts. A re-armed training replaces only the
        fields the new request sends and keeps the stored value of the others.

        A ``deploy=true`` training of ``kind=copilot`` with an ``agent`` also
        accepts an optional ``lease_holder`` that leases the deployment. A
        holder waits on at most one training per agent: its latest wins.
        """
        request_fields: Mapping[str, Any]
        if request.content_type and "multipart/form-data" in request.content_type:
            form = request.form or RequestParameters()
            request_fields = form
            files = request.files or RequestParameters()
            training_id = form.get("id")
            assistant_id = form.get("assistant_id")
            client_id = form.get("client_id")
            deploy = (form.get("deploy") or "").lower() == "true"
            zip_file = files.get("zip")
            if not zip_file:
                return json({"message": "zip file is required"}, status=400)
            zip_bytes: Optional[bytes] = zip_file.body
            encoded_training_data = None
            model_name: Optional[str] = training_id
        else:
            data = request.json
            request_fields = data
            training_id = data.get("id")
            assistant_id = data.get("assistant_id")
            client_id = data.get("client_id")
            deploy_raw = data.get("deploy", False)
            deploy = (
                str(deploy_raw).lower() == "true"
                if isinstance(deploy_raw, str)
                else bool(deploy_raw)
            )
            encoded_training_data = data.get("bot_config", {}).get("data", {})
            zip_bytes = None
            model_name = None

        if deploy and zip_bytes is None:
            return json({"message": "deploy=true requires a zip file"}, status=400)

        try:
            deployment_metadata = parse_deployment_metadata(request_fields)
        except InvalidDeploymentMetadataError as exc:
            return json({"message": str(exc)}, status=400)
        lease_holder = request_fields.get(LEASE_HOLDER_FIELD) or None

        if training_id in trainings:
            if not deploy:
                return json(
                    {"message": "Training with this id already exists"}, status=409
                )
            existing = trainings[training_id]
            if not existing.deploy:
                return json({"message": "Existing was not deploy=true"}, status=400)
            if zip_bytes is None:
                return json(
                    {"message": "Existing deploy=true requires a zip file"}, status=400
                )
            rearmed_metadata = existing.deployment_metadata.updated_with(
                deployment_metadata or DeploymentMetadata()
            )
            if error := lease_holder_error(lease_holder, deploy, rearmed_metadata):
                return json({"message": error}, status=400)
            existing.deployment_metadata = rearmed_metadata
            rearm_lease_holders(trainings, existing, lease_holder)
            existing.deploy_attempted = False
            existing.auto_deploy_error = None
            return json({"training_id": training_id, "model_name": existing.model_name})

        if not assistant_id:
            return json({"message": "Assistant id is required"}, status=400)

        if not training_id:
            return json({"message": "Training id is required"}, status=400)

        if error := lease_holder_error(
            lease_holder, deploy, deployment_metadata or DeploymentMetadata()
        ):
            return json({"message": error}, status=400)

        try:
            # file deepcode ignore PT: path traversal is prevented
            # by the `subpath` function found in the `rasa.model_manager.utils` module
            training_session = run_training(
                training_id=training_id,
                assistant_id=assistant_id,
                client_id=client_id,
                encoded_training_data=encoded_training_data,
                zip_bytes=zip_bytes,
                model_name=model_name,
                deploy=deploy,
                base_url=base_server_url(request),
            )
            if deployment_metadata is not None:
                training_session.deployment_metadata = deployment_metadata
            if lease_holder is not None:
                claim_lease_holder(trainings, training_session, lease_holder)
            trainings[training_id] = training_session
            return json(
                {"training_id": training_id, "model_name": training_session.model_name}
            )
        except InvalidPathException as exc:
            return json({"message": str(exc)}, status=403)
        except ValueError as exc:
            return json({"message": str(exc)}, status=400)
        except Exception as exc:
            return json({"message": str(exc)}, status=500)

    @bp.get("/training/<training_id>")
    @requires_studio_auth()
    async def get_training(
        request: Request, training_id: str
    ) -> ResponseStream | response.HTTPResponse:
        """Return the status of a training session.

        If ``stream_response=true`` is passed as a query parameter the response
        is an SSE stream that emits an event on every status/progress change and
        closes when the training reaches a terminal state.
        """
        training = trainings.get(training_id)
        if training is None:
            return json({"message": "Training not found"}, status=404)

        if request.args.get("stream_response", "").lower() != "true":
            return json(
                {
                    "training_id": training_id,
                    "assistant_id": training.assistant_id,
                    "client_id": training.client_id,
                    "progress": training.progress,
                    "model_name": training.model_name,
                    "status": training.status,
                    "logs": get_logs_content(training.log_id),
                }
            )

        terminal_statuses = {
            TrainingSessionStatus.DONE,
            TrainingSessionStatus.ERROR,
            TrainingSessionStatus.STOPPED,
        }

        async def stream_training(resp: ResponseStream) -> None:
            last_status: Optional[str] = None
            last_progress: Optional[int] = None
            keepalive_counter = 0

            while True:
                current_status = training.status
                current_progress = training.progress
                is_terminal = current_status in terminal_statuses

                if current_status != last_status or current_progress != last_progress:
                    payload: Dict[str, Any] = {
                        "training_id": training_id,
                        "status": current_status,
                        "progress": current_progress,
                    }
                    if is_terminal:
                        payload["logs"] = get_logs_content(training.log_id)
                    await resp.write(f"data: {json_stdlib.dumps(payload)}\n\n")
                    last_status = current_status
                    last_progress = current_progress

                if is_terminal:
                    break

                await asyncio.sleep(0.5)

                keepalive_counter += 1
                if keepalive_counter % 30 == 0:  # every ~15 s
                    await resp.write(": keepalive\n\n")

            if training.deploy and training.status == TrainingSessionStatus.DONE:
                # wait for _auto_deploy_bot to register a live bot session;
                # a STOPPED entry means an evicted bot not yet replaced
                for _ in range(20):
                    existing = running_bots.get(training_id)
                    if (
                        existing is not None
                        and existing.status != BotSessionStatus.STOPPED
                    ):
                        break
                    await asyncio.sleep(0.1)

                bot = running_bots.get(training_id)
                if bot is not None and bot.status != BotSessionStatus.STOPPED:
                    await _stream_bot_statuses(resp, bot, training_id)
                elif training.auto_deploy_error:
                    not_deployed_payload = json_stdlib.dumps(
                        {
                            "deployment_id": training_id,
                            "status": "not_deployed",
                            "logs": training.auto_deploy_error,
                        }
                    )
                    await resp.write(f"data: {not_deployed_payload}\n\n")

        return ResponseStream(stream_training, content_type="text/event-stream")

    @bp.delete("/training/<training_id>")
    @requires_studio_auth()
    async def stop_training(
        request: Request, training_id: str
    ) -> response.HTTPResponse:
        # this is a no-op if the training is already done
        if not (training := trainings.get(training_id)):
            return json({"message": "Training session not found"}, status=404)

        terminate_training(training)
        return json({"training_id": training_id})

    @bp.post("/bot")
    @requires_studio_auth()
    @limit_parallel_bot_runs()
    @ensure_minimum_disk_space()
    async def start_bot(request: Request) -> response.HTTPResponse:
        """Deploy a trained model.

        Besides ``deployment_id``, ``model_name`` and ``bot_config``, the JSON
        body accepts optional ``assistant_id``, ``agent``, ``commit`` and
        ``kind`` fields that are recorded on the deployment.
        """
        data = request.json
        deployment_id: Optional[str] = data.get("deployment_id")
        model_name: Optional[str] = data.get("model_name")
        encoded_configs: Dict[str, str] = data.get("bot_config", {})
        assistant_id = data.get("assistant_id")

        if deployment_id in running_bots:
            # fail, because there apparently is already a bot running with this id
            return json(
                {"message": "Bot with this deployment id already exists"}, status=409
            )

        if not deployment_id:
            return json({"message": "Deployment id is required"}, status=400)

        if not model_name:
            return json({"message": "Model name is required"}, status=400)

        if assistant_id is not None and not isinstance(assistant_id, str):
            return json(
                {"message": "Invalid 'assistant_id': expected a string."}, status=400
            )

        try:
            deployment_metadata = parse_deployment_metadata(data)
        except InvalidDeploymentMetadataError as exc:
            return json({"message": str(exc)}, status=400)

        base_url_path = base_server_url(request)
        try:
            bot_session = run_bot(
                deployment_id,
                model_name,
                base_url_path,
                encoded_configs,
            )
            bot_session.assistant_id = assistant_id or None
            if deployment_metadata is not None:
                bot_session.deployment_metadata = deployment_metadata
            running_bots[deployment_id] = bot_session
            return json(
                {
                    "deployment_id": deployment_id,
                    "status": bot_session.status,
                    "url": bot_session.url,
                }
            )
        except ModelNotFound:
            return json(
                {"message": f"Model with name '{model_name}' could not be found."},
                status=404,
            )
        except Exception as e:
            return json({"message": str(e)}, status=500)

    @bp.delete("/bot/<deployment_id>")
    @requires_studio_auth()
    async def stop_bot(request: Request, deployment_id: str) -> response.HTTPResponse:
        bot = running_bots.get(deployment_id)
        if bot is None:
            return json({"message": _BOT_NOT_FOUND_MESSAGE}, status=404)

        terminate_bot(bot)
        return json(
            {"deployment_id": deployment_id, "status": bot.status, "url": bot.url}
        )

    @bp.get("/bot/<deployment_id>")
    @requires_studio_auth()
    async def get_bot(
        request: Request, deployment_id: str
    ) -> ResponseStream | response.HTTPResponse:
        """Return the status of a bot deployment.

        If ``stream_response=true`` is passed as a query parameter the response
        is an SSE stream that emits an event on every status change and closes
        when the bot reaches ``stopped``.
        """
        bot = running_bots.get(deployment_id)
        if bot is None:
            return json({"message": _BOT_NOT_FOUND_MESSAGE}, status=404)

        if request.args.get("stream_response", "").lower() != "true":
            return json(_bot_status_json_payload(bot, deployment_id))

        async def stream_bot(resp: ResponseStream) -> None:
            await _stream_bot_statuses(resp, bot, deployment_id)

        return ResponseStream(stream_bot, content_type="text/event-stream")

    @bp.put("/bot/<deployment_id>/leases/<holder>")
    @requires_studio_auth(relay_audiences)
    async def put_deployment_lease(
        request: Request, deployment_id: str, holder: str
    ) -> response.HTTPResponse:
        """Acquire or renew ``holder``'s lease on a Copilot deployment.

        A new lease moves the holder off the agent's other Copilot
        deployments (see ``acquire_lease``). A renewal releases nothing.
        Returns 404 for an unknown deployment and 409 for one that is not a
        Copilot deployment or has stopped.
        """
        if not is_valid_lease_holder(holder):
            return json({"message": INVALID_LEASE_HOLDER_MESSAGE}, status=400)
        deployment = running_bots.get(deployment_id)
        if deployment is None:
            return json({"message": _BOT_NOT_FOUND_MESSAGE}, status=404)
        try:
            lease = acquire_lease(running_bots, deployment, holder)
        except LeaseNotAllowedError as exc:
            return json({"message": str(exc)}, status=HTTPStatus.CONFLICT)
        return json(
            {
                "deployment_id": deployment_id,
                **_lease_payload(lease),
                "acquired_at": lease.acquired_at.isoformat(),
            }
        )

    @bp.delete("/bot/<deployment_id>/leases/<holder>")
    @requires_studio_auth()
    async def delete_deployment_lease(
        request: Request, deployment_id: str, holder: str
    ) -> response.HTTPResponse:
        """Release ``holder``'s lease, stopping the deployment if it was the last.

        Idempotent: an unknown deployment or a missing lease also returns 204.
        """
        if not is_valid_lease_holder(holder):
            return json({"message": INVALID_LEASE_HOLDER_MESSAGE}, status=400)
        deployment = running_bots.get(deployment_id)
        if deployment is not None:
            release_lease(deployment, holder)
        return response.empty(status=HTTPStatus.NO_CONTENT)

    @bp.delete("/leases/<holder>")
    @requires_studio_auth(relay_audiences)
    async def delete_holder_leases(
        request: Request, holder: str
    ) -> response.HTTPResponse:
        """Release everything ``holder`` holds on the agent in the ``agent`` query.

        Drops the holder from the agent's trainings, so one still running is
        not deployed for it, and releases its leases on the agent's
        deployments. Use it when a session ends. Idempotent: returns 204 also
        when the holder holds nothing.
        """
        if not is_valid_lease_holder(holder):
            return json({"message": INVALID_LEASE_HOLDER_MESSAGE}, status=400)
        agent = request.args.get(AGENT_FIELD)
        if not agent:
            return json({"message": f"'{AGENT_FIELD}' is required."}, status=400)
        try:
            parse_deployment_metadata({AGENT_FIELD: agent})
        except InvalidDeploymentMetadataError as exc:
            return json({"message": str(exc)}, status=400)
        release_lease_holder(trainings, running_bots, holder, agent)
        return response.empty(status=HTTPStatus.NO_CONTENT)

    @bp.get("/bot/<deployment_id>/data")
    @requires_studio_auth()
    async def get_bot_data(
        request: Request, deployment_id: str
    ) -> response.HTTPResponse:
        """Proxy the bot's /data endpoint for browser-facing Inspector flows."""
        bot = _get_running_bot(deployment_id)
        if bot is None:
            return json({"message": _BOT_NOT_FOUND_MESSAGE}, status=404)

        status, body = await _fetch_bot_data(bot)
        return _bot_proxy_response(status, body)

    @bp.get("/bot/<deployment_id>/conversations/<conversation_id:path>/tracker")
    @requires_studio_auth(relay_audiences)
    async def get_bot_tracker(
        request: Request, deployment_id: str, conversation_id: str
    ) -> response.HTTPResponse:
        """Proxy a conversation tracker from the bot's Rasa server API."""
        bot = _get_running_bot(deployment_id)
        if bot is None:
            return json({"message": _BOT_NOT_FOUND_MESSAGE}, status=404)

        tracker_path = _tracker_path_for_conversation(conversation_id)
        if tracker_path is None:
            return json({"message": _INVALID_CONVERSATION_ID_MESSAGE}, status=400)

        status, body = await _fetch_bot_tracker(
            bot, tracker_path, params=_allowlisted_tracker_query_params(request)
        )
        return _bot_proxy_response(status, body)

    @bp.get("/bot/<deployment_id>/status")
    @requires_studio_auth(relay_audiences)
    async def get_bot_server_status(
        request: Request, deployment_id: str
    ) -> response.HTTPResponse:
        """Proxy the bot's Rasa ``/status``, reduced to its version fields.

        A successful response also carries the deployment's ``commit``, which
        the model service knows and the bot does not.
        """

        async def forward(bot: BotSession) -> response.HTTPResponse:
            status, body = await _fetch_bot_endpoint(
                bot, "status", "model_api.bot_status.fetch_failed"
            )
            payload = _forwarded_status_payload(body)
            if status == HTTPStatus.OK and isinstance(payload, dict):
                payload = {**payload, COMMIT_FIELD: bot.deployment_metadata.commit}
            return _bot_proxy_response(status, payload)

        return await _forward_to_running_bot(deployment_id, forward)

    @bp.post("/bot/<deployment_id>/webhooks/rest/webhook")
    @requires_studio_auth(relay_audiences)
    async def post_bot_rest_message(
        request: Request, deployment_id: str
    ) -> response.HTTPResponse:
        """Send one user message to the bot's REST channel (evaluation runs)."""
        payload = _simulated_message_payload(request.json)
        if payload is None:
            return json(
                {"message": _INVALID_WEBHOOK_PAYLOAD_MESSAGE},
                status=HTTPStatus.BAD_REQUEST,
            )

        async def forward(bot: BotSession) -> response.HTTPResponse:
            return await _forward_raw_to_bot(
                bot,
                "POST",
                "webhooks/rest/webhook",
                json_body=payload,
                params=_allowlisted_webhook_query_params(request),
            )

        return await _forward_to_running_bot(deployment_id, forward)

    @bp.post("/bot/<deployment_id>/conversations/<conversation_id:path>/tracker/events")
    @requires_studio_auth(relay_audiences)
    async def post_bot_slot_events(
        request: Request, deployment_id: str, conversation_id: str
    ) -> response.HTTPResponse:
        """Append slot events to a conversation (evaluation initial slots)."""
        events_path = _conversation_path(conversation_id, "tracker/events")
        if events_path is None:
            return json(
                {"message": _INVALID_CONVERSATION_ID_MESSAGE},
                status=HTTPStatus.BAD_REQUEST,
            )
        events = _slot_events_payload(request.json)
        if events is None:
            return json(
                {"message": _INVALID_TRACKER_EVENTS_MESSAGE},
                status=HTTPStatus.BAD_REQUEST,
            )

        async def forward(bot: BotSession) -> response.HTTPResponse:
            return await _forward_raw_to_bot(bot, "POST", events_path, json_body=events)

        return await _forward_to_running_bot(deployment_id, forward)

    @bp.get("/bot/<deployment_id>/conversations/<conversation_id:path>/engine_tokens")
    @requires_studio_auth(relay_audiences)
    async def get_bot_engine_tokens(
        request: Request, deployment_id: str, conversation_id: str
    ) -> response.HTTPResponse:
        """Proxy a conversation's accumulated engine token usage."""
        tokens_path = _conversation_path(conversation_id, "engine_tokens")
        if tokens_path is None:
            return json(
                {"message": _INVALID_CONVERSATION_ID_MESSAGE},
                status=HTTPStatus.BAD_REQUEST,
            )

        async def forward(bot: BotSession) -> response.HTTPResponse:
            return await _forward_raw_to_bot(bot, "GET", tokens_path)

        return await _forward_to_running_bot(deployment_id, forward)

    @bp.get("/bot/<deployment_id>/conversations/<conversation_id:path>/voice_usage")
    @requires_studio_auth(relay_audiences)
    async def get_bot_voice_usage(
        request: Request, deployment_id: str, conversation_id: str
    ) -> response.HTTPResponse:
        """Proxy a conversation's accumulated ASR and TTS usage."""
        usage_path = _conversation_path(conversation_id, "voice_usage")
        if usage_path is None:
            return json(
                {"message": _INVALID_CONVERSATION_ID_MESSAGE},
                status=HTTPStatus.BAD_REQUEST,
            )

        async def forward(bot: BotSession) -> response.HTTPResponse:
            return await _forward_raw_to_bot(bot, "GET", usage_path)

        return await _forward_to_running_bot(deployment_id, forward)

    @bp.get("/bot")
    @requires_studio_auth(relay_audiences)
    async def list_bots(request: Request) -> response.HTTPResponse:
        """List deployments with their agent, commit, kind and project.

        The optional ``agent``, ``project`` and ``kind`` query parameters
        narrow the list; when several are set, a deployment must match all of
        them. A malformed ``agent`` or ``kind`` returns 400.
        """
        try:
            metadata_filter = parse_deployment_metadata(
                {
                    AGENT_FIELD: request.args.get(AGENT_FIELD),
                    KIND_FIELD: request.args.get(KIND_FIELD),
                }
            )
        except InvalidDeploymentMetadataError as exc:
            return json({"message": str(exc)}, status=400)
        project = request.args.get(_PROJECT_FIELD)

        bots = [
            {
                "deployment_id": bot.deployment_id,
                "status": bot.status,
                "returncode": bot.returncode,
                "url": bot.url,
                **_deployment_metadata_payload(bot),
                **_started_at_payload(bot),
                _LEASES_FIELD: _leases_payload(bot),
            }
            for bot in running_bots.values()
            if _deployment_matches_filters(bot, metadata_filter, project)
        ]
        return json({"deployment_sessions": bots, "total_number": len(bots)})

    @bp.route("/models/<model_name>", methods=["GET"])
    @requires_studio_auth()
    async def send_model(
        request: Request, model_name: str
    ) -> response.ResponseStream | response.HTTPResponse:
        try:
            model_path = path_to_model(model_name)

            # get size of model file
            model_size = os.stat(model_path)

            return await response.file_stream(
                model_path, headers={"Content-Length": str(model_size.st_size)}
            )
        except NotFound:
            return json({"message": "Model not found"}, status=404)
        except ModelNotFound:
            return json({"message": "Model not found"}, status=404)

    @bp.route("/models/<model_name>", methods=["HEAD"])
    @requires_studio_auth()
    async def head_model(request: Request, model_name: str) -> response.HTTPResponse:
        try:
            model_size = size_of_model(model_name)

            structlogger.debug(
                "model_api.internal.head_model",
                model_name=model_name,
                size=model_size,
            )
            return response.raw(
                b"", status=200, headers={"Content-Length": str(model_size)}
            )
        except ModelNotFound:
            return response.raw(b"", status=404)

    @bp.post("/defaults")
    @requires_studio_auth()
    async def get_defaults(request: Request) -> response.HTTPResponse:
        """Returns the system defaults like prompts, patterns, etc."""
        body = request.json or {}
        config_yaml = body.get("config")
        if config_yaml is None:
            exc = ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                "Missing `config` key in request body.",
            )
            return response.json(exc.error_info, status=exc.status)

        endpoints_yaml = body.get("endpoints")
        if endpoints_yaml is None:
            exc = ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                "Missing `endpoints` key in request body.",
            )
            return response.json(exc.error_info, status=exc.status)

        try:
            defaults = get_rasa_defaults(config_yaml, endpoints_yaml)
        except (YAMLError, InvalidConfigException) as e:
            exc = ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "InitDataError",
                f"Failed to load defaults. Error: {e!s}",
            )
            return response.json(exc.error_info, status=exc.status)
        return response.json(defaults.model_dump(exclude_none=True))

    @bp.get("/project_template")
    @requires_studio_auth()
    async def get_project_template(request: Request) -> response.HTTPResponse:
        """Return initial project template data."""
        template = request.args.get("template", ProjectTemplateName.CALM_DEFAULT.value)
        template = _LEGACY_PROJECT_TEMPLATE_NAMES.get(template, template)

        try:
            template_enum = ProjectTemplateName(template)
        except ValueError:
            valid_templates = ", ".join([t.value for t in ProjectTemplateName])
            exc = ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                f"Unknown template '{template}'. Valid templates: {valid_templates}",
            )
            return response.json(exc.error_info, status=exc.status)

        if template_enum == ProjectTemplateName.MANTLE:
            exc = ErrorResponse(
                HTTPStatus.BAD_REQUEST,
                "BadRequest",
                "The mantle template is not a CALM project. "
                "Use calm-default, calm-basic, or calm-tutorial.",
            )
            return response.json(exc.error_info, status=exc.status)

        template_dir = scaffold_path(template_enum)
        if not os.path.isdir(template_dir):
            exc = ErrorResponse(
                HTTPStatus.INTERNAL_SERVER_ERROR,
                "InitDataError",
                f"Template directory '{template_dir}' not found.",
            )
            return response.json(exc.error_info, status=exc.status)

        assistant_name, parts = build_calm_import_parts(
            data_path=f"{template_dir}/data",
            domain_path=f"{template_dir}/{template_domain_path[template_enum]}",
            config_path=f"{template_dir}/config.yml",
            endpoints_path=f"{template_dir}/endpoints.yml",
            assistant_name=template_enum.value,
        )

        defaults = get_rasa_defaults(
            config_yaml=dump_obj_as_yaml_to_string(parts.config),
            endpoints_yaml=dump_obj_as_yaml_to_string(parts.endpoints),
        )
        return response.json(
            {
                **parts.model_dump(exclude_none=True),
                "assistantName": assistant_name,
                "defaults": defaults.model_dump(exclude_none=True),
                "version": rasa.__version__,
            }
        )

    return bp


def external_blueprint() -> Blueprint:
    """Create a blueprint for the model manager API."""
    from rasa.core.channels.socketio import SocketBlueprint

    # `cors_allowed_origins` must stay set to the configured allowlist: in
    # python-engineio an empty list is a sentinel that disables Origin
    # validation altogether, and browsers do not apply CORS to WebSocket
    # handshakes, so this is the only origin check protecting the upgrade.
    sio_server = AsyncServer(
        async_mode="sanic", cors_allowed_origins=config.CORS_ORIGINS
    )
    bp = SocketBlueprint(sio_server, "", "model_api")

    create_bridge_server(sio_server, running_bots)

    bp.add_route(service_health, "/health", name="health")

    return bp


def register_blueprints(app: Sanic, url_prefix: str) -> None:
    """Register the model-service blueprints in the layout for this prefix.

    Studio 1.x (prefix `talk`): the REST API lives at the root,
    reachable only inside the cluster; the prefix serves socket.io and the
    health check, behind the ingress. Studio 2.x (any other prefix): both
    blueprints live under the prefix. `GET /` answers health in both
    layouts, for deployment liveness probes.
    """
    app.blueprint(external_blueprint(), url_prefix=url_prefix)
    if url_prefix.strip("/") == config.STUDIO_V1_PATH_PREFIX:
        app.blueprint(internal_blueprint())
    else:
        app.blueprint(internal_blueprint(), url_prefix=url_prefix)
    app.add_route(service_health, "/", name="root_health")


def size_of_model(model_name: str) -> Optional[int]:
    """Return the size of a model."""
    model_file_name = f"{model_name}.{MODEL_ARCHIVE_EXTENSION}"
    model_path = subpath(models_base_path(), model_file_name)

    if os.path.exists(model_path):
        return os.path.getsize(model_path)

    if config.SERVER_MODEL_REMOTE_STORAGE:
        structlogger.debug(
            "model_api.storage.fetching_remote_model_size",
            model_name=model_file_name,
        )
        return fetch_size_of_remote_model(
            model_file_name, config.SERVER_MODEL_REMOTE_STORAGE, model_path
        )
    raise ModelNotFound("Model not found.")


def path_to_model(model_name: str) -> Optional[str]:
    """Return the path to a local model."""
    model_file_name = f"{model_name}.{MODEL_ARCHIVE_EXTENSION}"
    model_path = subpath(models_base_path(), model_file_name)

    if os.path.exists(model_path):
        return model_path

    if config.SERVER_MODEL_REMOTE_STORAGE:
        structlogger.info(
            "model_api.storage.fetching_remote_model",
            model_name=model_file_name,
        )
        return fetch_remote_model_to_dir(
            model_file_name,
            models_base_path(),
            config.SERVER_MODEL_REMOTE_STORAGE,
        )

    raise ModelNotFound("Model not found.")
