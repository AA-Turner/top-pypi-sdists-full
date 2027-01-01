import asyncio
import base64
import contextlib
import json
import os
import re
import shutil
import subprocess
import time
from datetime import datetime, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Mapping, Optional, Set, Union
from weakref import WeakKeyDictionary

import aiohttp
import structlog
from pydantic import BaseModel, ConfigDict, Field
from ruamel.yaml import YAML

from rasa.constants import MODEL_ARCHIVE_EXTENSION
from rasa.core.channels.constants import INSPECTOR_SOCKETIO_PATH
from rasa.exceptions import ModelNotFound
from rasa.mantle.config.channels import CHANNELS_KEY, ENABLED_KEY
from rasa.model_manager import config
from rasa.model_manager.deployment_lease import Lease, is_lease_expired
from rasa.model_manager.deployment_metadata import DeploymentMetadata
from rasa.model_manager.utils import (
    SHORT_CONFIG_FILES,
    SHORT_CONFIG_KEYS,
    logs_path,
    models_base_path,
    validate_relative_bot_path,
)
from rasa.model_manager.warm_rasa_process import start_rasa_process
from rasa.shared.constants import DEFAULT_CREDENTIALS_PATH
from rasa.shared.engine_version import is_mantle_cli_context
from rasa.shared.project_structure import MANTLE_INTEGRATIONS_FILE
from rasa.shared.utils.yaml import read_yaml
from rasa.studio.prompts import handle_prompts
from rasa.utils.io import subpath
from rasa.utils.url_tools import strip_url_credentials

structlogger = structlog.get_logger()

_SAFE_DEPLOYMENT_ID = re.compile(r"^[a-zA-Z0-9_-]+$")


class AllBotsRecentlyActiveError(Exception):
    """Raised when no running bot has been inactive long enough to be evicted."""


class NoFreeSlotError(Exception):
    """Raised when every running or starting bot holds a live lease."""


INSPECTOR_CHANNEL_NAME = "inspector"

# How long the old process of a restarted bot gets to shut down before it is
# killed, and how long a killed process gets to disappear.
# How long a new bot process has to stay up before the bot is moved to it.
NEW_BOT_PROCESS_SURVIVAL_SECONDS = 2.0
PREVIOUS_BOT_PROCESS_EXIT_TIMEOUT_SECONDS = 10.0
KILLED_PROCESS_EXIT_TIMEOUT_SECONDS = 2.0
_PROCESS_EXIT_POLL_INTERVAL_SECONDS = 0.1

_restart_locks: "WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock]" = (
    WeakKeyDictionary()
)

INSPECTOR_CHANNEL_NOT_CONFIGURED_ERROR = (
    "Inspector channel not configured in integrations.yml or credentials.yml"
)


class BotSessionStatus(str, Enum):
    """Enum for the bot status."""

    QUEUED = "queued"
    RUNNING = "running"
    STOPPED = "stopped"


class BotRestartOutcome(str, Enum):
    """What happened to one bot when all running bots were restarted."""

    RESTARTED = "restarted"
    FAILED = "failed"
    SKIPPED = "skipped"


class BotSession(BaseModel):
    """Store information about a running bot."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    deployment_id: str
    status: BotSessionStatus
    process: subprocess.Popen
    url: str
    internal_url: str
    port: int
    log_id: str
    returncode: Optional[int] = None
    last_active_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    # Set when this process starts, so a redeploy that reuses the deployment
    # id still reports a new value.
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    error: Optional[str] = None
    assistant_id: Optional[str] = None
    deployment_metadata: DeploymentMetadata = DeploymentMetadata()
    leases: Dict[str, Lease] = Field(default_factory=dict)
    # Holders who leased this deployment while it was starting. Their leases on
    # the agent's other Copilot deployments are released once this one runs.
    pending_handovers: Set[str] = Field(default_factory=set)

    def is_alive(self) -> bool:
        """Check if the bot is alive."""
        return self.process.poll() is None

    def is_status_indicating_alive(self) -> bool:
        """Check if the status indicates that the bot is alive."""
        return self.status in {BotSessionStatus.QUEUED, BotSessionStatus.RUNNING}

    def has_died_recently(self) -> bool:
        """Check if the bot has died recently.

        Process will indicate that the bot exited,
        but status is not yet updated.
        """
        return self.is_status_indicating_alive() and not self.is_alive()

    async def completed_startup_recently(self) -> bool:
        """Check if the bot has completed startup recently."""
        return self.status == BotSessionStatus.QUEUED and await is_bot_startup_finished(
            self
        )


def bot_path(deployment_id: str) -> str:
    """Return the path to the bot directory for a given deployment id.

    Raises ValueError if deployment_id contains characters other than
    alphanumerics, hyphens, or underscores, preventing path traversal.
    """
    if not _SAFE_DEPLOYMENT_ID.match(deployment_id):
        raise ValueError(f"Invalid deployment_id: {deployment_id!r}")
    bots_dir = os.path.abspath(f"{config.SERVER_BASE_WORKING_DIRECTORY}/bots")
    return subpath(bots_dir, deployment_id)


def _load_yaml_mapping(path: str) -> Optional[Dict[str, Any]]:
    """Load a root-level YAML mapping, or return None if there is none.

    The file is loaded without environment-variable expansion so that unrelated,
    unset ``${...}`` references elsewhere in it (e.g. another channel's token)
    don't turn a presence-only check into a parse error.
    """
    if not os.path.isfile(path):
        return None

    yaml = YAML(typ="safe", pure=True)
    with open(path, encoding="utf-8") as yaml_file:
        content = yaml.load(yaml_file)

    return content if isinstance(content, dict) else None


def _is_channel_enabled(channel_config: Any) -> bool:
    """Return whether a Mantle ``channels:`` entry is switched on.

    Mirrors :func:`rasa.mantle.config.channels.parse_channels`: an entry counts
    as enabled unless it explicitly says ``enabled: false``, so ``inspector:``,
    ``inspector: {}`` and ``inspector: {enabled: true}`` all pass. Only a
    mapping can carry the flag; anything else is left to the stricter parser
    that runs at bot startup.
    """
    if not isinstance(channel_config, Mapping):
        return True

    return channel_config.get(ENABLED_KEY, True) is not False


def has_inspector_channel_configured(bot_base_path: str) -> bool:
    """Return whether the assistant declares an inspector input channel.

    Both project layouts are accepted, since the model manager serves v1 and
    Mantle assistants side by side:

    - Mantle: ``inspector`` under the ``channels`` key of ``integrations.yml``,
      unless it is switched off with ``enabled: false``.
    - CALM v1: a top-level ``inspector`` key in ``credentials.yml``.

    Either file satisfying the check is enough, deliberately looser than
    ``resolve_channels_config``, which uses
    :func:`~rasa.shared.engine_version.is_mantle_cli_context`: a two-of-three
    Mantle layout, or a Mantle archive beside ``integrations.yml`` when
    ``skills/`` is absent. Deployed bot directories are assembled from a
    ``/bot`` payload that need not carry ``skills/``, so this check reads
    ``integrations.yml`` directly.
    """
    integrations = _load_yaml_mapping(subpath(bot_base_path, MANTLE_INTEGRATIONS_FILE))
    if integrations is not None:
        channels = integrations.get(CHANNELS_KEY)
        if isinstance(channels, dict) and INSPECTOR_CHANNEL_NAME in channels:
            return _is_channel_enabled(channels[INSPECTOR_CHANNEL_NAME])

    credentials = _load_yaml_mapping(subpath(bot_base_path, DEFAULT_CREDENTIALS_PATH))
    return credentials is not None and INSPECTOR_CHANNEL_NAME in credentials


def inspector_socketio_path(bot_base_path: str) -> str:
    """Return the Socket.IO path the agent's inspector channel listens on.

    Operators may override ``socketio_path`` per channel, so the bridge cannot
    assume the shipped default. Falls back to it whenever the agent does not
    say otherwise, which is the common case.
    """
    credentials = _load_yaml_mapping(subpath(bot_base_path, DEFAULT_CREDENTIALS_PATH))
    inspector = (credentials or {}).get(INSPECTOR_CHANNEL_NAME)
    if not isinstance(inspector, dict):
        return INSPECTOR_SOCKETIO_PATH

    return inspector.get("socketio_path") or INSPECTOR_SOCKETIO_PATH


def has_model_server_configured(bot_base_path: str) -> bool:
    """Return whether endpoints.yml defines a `models` (model server) entry.

    A `models` entry configures Rasa's model-server polling mechanism, which
    swaps the running agent's model on a background schedule independently of
    the model manager's own train/deploy/evict lifecycle. It is not supported
    for bots managed by the model manager.
    """
    endpoints = _load_yaml_mapping(subpath(bot_base_path, "endpoints.yml"))
    return endpoints is not None and "models" in endpoints


def check_inspector_channel_configuration(bot: BotSession) -> None:
    """Record a deployment error when the inspector channel is unavailable."""
    if has_inspector_channel_configured(bot_path(bot.deployment_id)):
        bot.error = None
    else:
        bot.error = INSPECTOR_CHANNEL_NOT_CONFIGURED_ERROR


async def is_bot_startup_finished(bot: BotSession) -> bool:
    """Send a request to the bot to see if the bot is up and running."""
    health_timeout = aiohttp.ClientTimeout(total=5, sock_connect=2, sock_read=3)
    try:
        async with aiohttp.ClientSession(timeout=health_timeout) as session:
            # can't use /status as by default the bot API is not enabled, only
            # the input channel
            async with session.get(f"{bot.internal_url}/license") as resp:
                return resp.status == 200
    except aiohttp.client_exceptions.ClientConnectorError:
        return False


def set_bot_status_to_stopped(bot: BotSession) -> None:
    """Set a bots state to stopped."""
    structlogger.info(
        "model_runner.bot_stopped",
        deployment_id=bot.deployment_id,
        status=bot.process.returncode,
    )
    bot.status = BotSessionStatus.STOPPED
    bot.returncode = bot.process.returncode


def set_bot_status_to_running(bot: BotSession) -> None:
    """Set a bots state to running."""
    structlogger.info(
        "model_runner.bot_running",
        deployment_id=bot.deployment_id,
    )
    bot.status = BotSessionStatus.RUNNING
    bot.last_active_at = datetime.now(timezone.utc)


def get_open_port() -> int:
    """Get an open port on the system that is not in use yet."""
    # from https://stackoverflow.com/questions/2838244/get-open-tcp-port-in-python/2838309#2838309
    import socket

    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("", 0))
    s.listen(1)
    port = s.getsockname()[1]
    s.close()
    return port


def prepare_bot_directory(
    bot_base_path: str,
    model_name: str,
    raw_configs: Dict[str, bytes],
) -> None:
    """Prepare the bot directory for a new bot session."""
    if not os.path.exists(bot_base_path):
        os.makedirs(bot_base_path, exist_ok=True)
    else:
        shutil.rmtree(bot_base_path, ignore_errors=True)

    model_file_name = f"{model_name}.{MODEL_ARCHIVE_EXTENSION}"
    model_path = subpath(models_base_path(), model_file_name)

    if config.SERVER_MODEL_REMOTE_STORAGE and not os.path.exists(model_path):
        fetch_remote_model_to_dir(
            model_file_name,
            models_base_path(),
            config.SERVER_MODEL_REMOTE_STORAGE,
        )

    if not os.path.exists(model_path):
        raise ModelNotFound(f"Model '{model_file_name}' not found in '{model_path}'.")

    os.makedirs(subpath(bot_base_path, "models"), exist_ok=True)
    shutil.copy(
        src=model_path,
        dst=subpath(bot_base_path, "models"),
    )

    write_project_tree_files(raw_configs, bot_base_path)


def fetch_remote_model_to_dir(
    model_name: str, target_path: str, storage_type: str
) -> str:
    """Fetch the model from remote storage.

    Returns the path to the model directory.
    """
    from rasa.core.persistor import get_persistor

    persistor = get_persistor(storage_type)

    # we know there must be a persistor, because the config is set
    # this is here to please the type checker for the call below
    assert persistor is not None

    try:
        return persistor.retrieve(model_name=model_name, target_path=target_path)
    except FileNotFoundError as e:
        raise ModelNotFound("Model not found") from e


def fetch_size_of_remote_model(
    model_name: str, storage_type: str, model_path: str
) -> int:
    """Fetch the size of the model from remote storage."""
    from rasa.core.persistor import get_persistor

    persistor = get_persistor(storage_type)

    # we now there must be a persistor, because the config is set
    # this is here to please the type checker for the call below
    assert persistor is not None

    return persistor.size_of_persisted_model(
        model_name=model_name, target_path=model_path
    )


def start_bot_process(
    deployment_id: str, bot_base_path: str, base_url_path: str
) -> BotSession:
    port = get_open_port()

    # No channel-config flag is passed: `rasa run` has no `--integrations`
    # option. The process runs with `cwd=bot_base_path`, so channel loading
    # resolves `integrations.yml` (Mantle) or `credentials.yml` (CALM v1) from
    # the bot directory itself. Mantle rejects `--endpoints` even when that
    # file is missing, so the flag is passed only for CALM.
    model_path = f"{bot_base_path}/models"
    arguments = ["run"]
    if not is_mantle_cli_context(project_root=bot_base_path, model_path=model_path):
        arguments.extend(["--endpoints", f"{bot_base_path}/endpoints.yml"])
    arguments.extend(
        [
            "--debug",
            "--enable-api",
            f"--port={port}",
            "--model",
            model_path,
        ]
    )

    structlogger.debug(
        "model_runner.bot.starting_command",
        deployment_id=deployment_id,
        arguments=" ".join(arguments),
    )

    warm_process = start_rasa_process(cwd=bot_base_path, arguments=arguments)

    internal_bot_url = f"http://localhost:{port}"

    structlogger.info(
        "model_runner.bot.starting",
        deployment_id=deployment_id,
        log=logs_path(warm_process.log_id),
        url=internal_bot_url,
        port=port,
        pid=warm_process.process.pid,
    )

    return BotSession(
        deployment_id=deployment_id,
        status=BotSessionStatus.QUEUED,
        process=warm_process.process,
        url=f"{base_url_path}?deployment_id={deployment_id}",
        internal_url=internal_bot_url,
        port=port,
        log_id=warm_process.log_id,
    )


def decode_bot_configs(
    encoded_configs: Mapping[str, Union[str, Dict[str, str]]],
) -> Dict[str, bytes]:
    """Decode base64-encoded bot config files to raw bytes."""
    return {
        k: base64.b64decode(v)
        for k, v in encoded_configs.items()
        if k in SHORT_CONFIG_KEYS and isinstance(v, str)
    }


def run_bot(
    deployment_id: str,
    model_name: str,
    base_url_path: str,
    encoded_configs: Mapping[str, Union[str, Dict[str, str]]],
) -> BotSession:
    """Deploy a bot based on a given training id."""
    with structlog.contextvars.bound_contextvars(model_name=model_name):
        bot_base_path = bot_path(deployment_id)
        prepare_bot_directory(
            bot_base_path, model_name, decode_bot_configs(encoded_configs)
        )
        prompts = encoded_configs.get("prompts")
        if isinstance(prompts, dict):
            handle_prompts(prompts, Path(bot_base_path))
        return start_bot_process(deployment_id, bot_base_path, base_url_path)


def write_project_tree_files(raw_configs: Dict[str, bytes], base_path: str) -> None:
    """Write assistant files into the bot working directory.

    Short keys (``config`` / ``credentials`` / ``integrations`` / ``endpoints``)
    map to hardcoded YAML filenames. Every other key is treated as a relative
    path under ``base_path``.

    Security: relative path keys are validated via
    ``validate_relative_bot_path`` + ``subpath()`` to prevent directory
    traversal.
    """
    for key, content in raw_configs.items():
        if key in SHORT_CONFIG_KEYS:
            if not content:
                continue
            target = subpath(base_path, SHORT_CONFIG_FILES[key])
        else:
            validate_relative_bot_path(key)
            target = subpath(base_path, key)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(content)


def add_studio_event_broker(deployment_id: str, bot_base_path: str) -> None:
    """Point a Mantle deployment's event broker at Studio, unless it has one.

    Appends an http ``event_broker`` block to the deployment's own
    ``integrations.yml`` as text, so the user's formatting and ``${VAR}``
    references stay as written. The block names Studio's preview client and
    refers to its secret as ``${VAR}`` text, which the HTTP broker expands when
    it requests a token. Does nothing for CALM bots, when no Studio events URL
    is configured, when the file already has a top-level ``event_broker`` key
    (even an empty one), when the file is not a valid YAML mapping, or when
    the client secret variable is unset in the model service environment.
    """
    url = config.studio_events_url()
    if not url:
        return

    model_path = f"{bot_base_path}/models"
    if not is_mantle_cli_context(project_root=bot_base_path, model_path=model_path):
        return

    integrations_file = Path(subpath(bot_base_path, MANTLE_INTEGRATIONS_FILE))
    existing = (
        integrations_file.read_text(encoding="utf-8")
        if integrations_file.exists()
        else ""
    )

    try:
        # Parse only to look for the key; expanding `${VAR}` could fail here.
        parsed = read_yaml(existing, expand_env_vars=False)
    except Exception as e:
        structlogger.warning(
            "model_runner.studio_event_broker.invalid_integrations",
            deployment_id=deployment_id,
            error=str(e),
        )
        return

    if not isinstance(parsed, dict):
        structlogger.warning(
            "model_runner.studio_event_broker.integrations_not_a_mapping",
            deployment_id=deployment_id,
        )
        return

    if "event_broker" in parsed:
        structlogger.debug(
            "model_runner.studio_event_broker.skipped_user_broker",
            deployment_id=deployment_id,
        )
        return

    client_secret_var = config.STUDIO_EVENTS_CLIENT_SECRET_ENV_VAR
    if not os.environ.get(client_secret_var):
        structlogger.warning(
            "model_runner.studio_event_broker.no_client_secret",
            deployment_id=deployment_id,
            missing=client_secret_var,
        )
        return

    separator = "\n" if existing and not existing.endswith("\n") else ""
    # A JSON string is a valid double-quoted YAML scalar, with `"` and `\` escaped.
    block = (
        f"event_broker:\n  type: http\n  url: {json.dumps(url)}\n"
        f"  client_id: {config.STUDIO_PREVIEW_CLIENT_ID}\n"
        f"  client_secret: ${{{client_secret_var}}}\n"
    )
    updated = existing + separator + block
    # `read_yaml` reads falsy documents such as `{}` or `null` as an empty mapping,
    # and appending to them breaks the file.
    if not _has_studio_event_broker(updated, url):
        structlogger.warning(
            "model_runner.studio_event_broker.append_failed",
            deployment_id=deployment_id,
        )
        return

    integrations_file.write_text(updated, encoding="utf-8")
    structlogger.info(
        "model_runner.studio_event_broker.added",
        deployment_id=deployment_id,
        url=strip_url_credentials(url),
    )


def _has_studio_event_broker(content: str, url: str) -> bool:
    try:
        parsed = read_yaml(content, expand_env_vars=False)
    except Exception:
        return False
    broker = parsed.get("event_broker") if isinstance(parsed, dict) else None
    return isinstance(broker, dict) and broker.get("url") == url


def run_bot_from_raw_configs(
    deployment_id: str,
    model_name: str,
    base_url_path: str,
    raw_configs: Dict[str, bytes],
) -> BotSession:
    """Deploy a bot using raw (unencoded) config files from a training zip."""
    with structlog.contextvars.bound_contextvars(model_name=model_name):
        bot_base_path = bot_path(deployment_id)
        prepare_bot_directory(bot_base_path, model_name, raw_configs)
        add_studio_event_broker(deployment_id, bot_base_path)
        return start_bot_process(deployment_id, bot_base_path, base_url_path)


async def update_bot_status(bot: BotSession) -> None:
    """Update the status of a bot based on the process return code."""
    process = bot.process
    try:
        if bot.has_died_recently():
            set_bot_status_to_stopped(bot)
        elif await bot.completed_startup_recently():
            if bot.process is not process:
                # Restarted while the check was waiting: the answer came from
                # the old process, and the new one may not be ready yet.
                return
            set_bot_status_to_running(bot)
            check_inspector_channel_configuration(bot)
    except Exception as e:
        structlogger.error("model_runner.update_bot_status.error", error=str(e))


def terminate_bot(bot: BotSession) -> None:
    """Terminate the bot process."""
    if not bot.is_status_indicating_alive():
        # if the bot is not running, we don't need to terminate it
        return

    try:
        bot.process.terminate()
        structlogger.info(
            "model_runner.stop_bot.stopped",
            deployment_id=bot.deployment_id,
            status=bot.process.returncode,
        )
        bot.status = BotSessionStatus.STOPPED
        bot.returncode = bot.process.returncode
    except ProcessLookupError:
        structlogger.debug(
            "model_runner.stop_bot.process_not_found",
            deployment_id=bot.deployment_id,
        )


async def restart_running_bots(
    running_bots: Dict[str, BotSession],
) -> Dict[str, BotRestartOutcome]:
    """Restart every running or starting bot on a fresh process, one by one.

    A bot process keeps the environment it was started with. After the
    environment of this service changed, restarting moves each bot to a
    process that holds the new one. The bot keeps its deployment id, URL,
    metadata and leases; conversations held in the old process are lost.

    The next bot is only started once the old process of the previous one
    has exited, so at most one extra bot process runs at any time. Other
    requests are served while this waits. A call made while another one is
    still running waits for it to finish and then restarts the bots once
    more; whether that second round is needed is for the caller to decide.

    One bot failing does not stop the others. A bot whose new process could
    not be started, or exited within its first two seconds, keeps running on
    its old process. A new process that dies later, for example while it
    loads the model, leaves the bot stopped.

    Args:
        running_bots: The current mapping of deployment IDs to bot sessions.

    Returns:
        The outcome per deployment id, for the bots that were alive when the
        call started. A bot that was stopped, removed or redeployed before
        its turn came is left alone and reported as skipped.
    """
    async with _restart_lock():
        return await _restart_running_bots_one_by_one(running_bots)


def _restart_lock() -> asyncio.Lock:
    """Return the lock that keeps two restarts from overlapping.

    There is one lock per event loop, created on first use, because a lock
    cannot be shared between loops.
    """
    return _restart_locks.setdefault(asyncio.get_running_loop(), asyncio.Lock())


async def _restart_running_bots_one_by_one(
    running_bots: Dict[str, BotSession],
) -> Dict[str, BotRestartOutcome]:
    """Restart the bots that are alive now; see `restart_running_bots`."""
    outcomes: Dict[str, BotRestartOutcome] = {}
    alive_bots = [
        bot for bot in running_bots.values() if bot.is_status_indicating_alive()
    ]
    for bot in alive_bots:
        if _is_no_longer_restartable(running_bots, bot):
            outcomes[bot.deployment_id] = BotRestartOutcome.SKIPPED
            continue
        try:
            outcomes[bot.deployment_id] = await _restart_bot(running_bots, bot)
        except Exception as e:
            # Whatever one bot raises, the remaining bots are still restarted.
            # The message is left out: it may quote the environment.
            structlogger.error(
                "model_runner.restart_bot.failed",
                deployment_id=bot.deployment_id,
                error_type=type(e).__name__,
            )
            outcomes[bot.deployment_id] = BotRestartOutcome.FAILED
    return outcomes


def _is_no_longer_restartable(
    running_bots: Dict[str, BotSession], bot: BotSession
) -> bool:
    """Tell whether a bot was stopped, removed or redeployed in the meantime."""
    return (
        running_bots.get(bot.deployment_id) is not bot
        or not bot.is_status_indicating_alive()
    )


async def _restart_bot(
    running_bots: Dict[str, BotSession], bot: BotSession
) -> BotRestartOutcome:
    """Move one bot to a new process, once that process is seen to stay up.

    The session is left untouched until the new process has survived its
    first moments. Whenever the new process is not taken over, also when
    this is cancelled, it is stopped and its log removed.

    Raises:
        ModelNotFound: If the bot directory no longer holds a model.
    """
    replacement = _start_replacement_process(bot)
    taken_over = False
    try:
        if await _has_exited_within(
            replacement.process, NEW_BOT_PROCESS_SURVIVAL_SECONDS
        ):
            structlogger.error(
                "model_runner.restart_bot.new_process_exited",
                deployment_id=bot.deployment_id,
            )
            return BotRestartOutcome.FAILED
        # Another request may have stopped or removed the bot during the wait.
        if _is_no_longer_restartable(running_bots, bot):
            return BotRestartOutcome.SKIPPED
        previous_process, previous_log_id = bot.process, bot.log_id
        _move_bot_to_process(bot, replacement)
        taken_over = True
    finally:
        if not taken_over:
            await _retire_process(
                bot.deployment_id, replacement.process, replacement.log_id
            )
    # Only the old process and its log are touched from here on. Another
    # request may stop or remove the session while this waits.
    await _retire_process(bot.deployment_id, previous_process, previous_log_id)
    return BotRestartOutcome.RESTARTED


def _start_replacement_process(bot: BotSession) -> BotSession:
    """Start a new process for a bot from its existing directory.

    Raises:
        ModelNotFound: If the bot directory no longer holds a model.
    """
    bot_base_path = bot_path(bot.deployment_id)
    if not os.path.isdir(subpath(bot_base_path, "models")):
        raise ModelNotFound(f"No model in the directory of '{bot.deployment_id}'.")

    base_url_path = bot.url.partition("?")[0]
    return start_bot_process(bot.deployment_id, bot_base_path, base_url_path)


def _move_bot_to_process(bot: BotSession, replacement: BotSession) -> None:
    """Point a bot session at the process of `replacement`.

    The session object is updated in place: status streams and leases hold
    on to it. Nothing is awaited, so the status loop never sees a session
    that is half moved.
    """
    previous_pid = bot.process.pid
    bot.process = replacement.process
    bot.port = replacement.port
    bot.internal_url = replacement.internal_url
    bot.log_id = replacement.log_id
    bot.status = replacement.status
    bot.started_at = replacement.started_at
    bot.returncode = None
    bot.error = None
    structlogger.info(
        "model_runner.restart_bot.restarted",
        deployment_id=bot.deployment_id,
        port=bot.port,
        pid=bot.process.pid,
        previous_pid=previous_pid,
    )


async def _retire_process(
    deployment_id: str, process: subprocess.Popen, log_id: str
) -> None:
    """Stop a bot process that is no longer used and remove its log.

    Returns once the process has exited. A process that ignores the request
    to terminate is killed. A failure here is logged and not raised, so it
    does not decide how the restart ends.
    """
    try:
        process.terminate()
    except ProcessLookupError:
        # The process exited on its own in the meantime.
        pass
    except OSError as e:
        structlogger.warning(
            "model_runner.restart_bot.previous_process_not_terminated",
            deployment_id=deployment_id,
            previous_pid=process.pid,
            error_type=type(e).__name__,
        )
        return

    if not await _has_exited_within(process, PREVIOUS_BOT_PROCESS_EXIT_TIMEOUT_SECONDS):
        with contextlib.suppress(OSError):
            process.kill()
        if not await _has_exited_within(process, KILLED_PROCESS_EXIT_TIMEOUT_SECONDS):
            structlogger.warning(
                "model_runner.restart_bot.previous_process_still_running",
                deployment_id=deployment_id,
                previous_pid=process.pid,
            )
            return

    # Cleaning up a project only removes the log of the current process.
    with contextlib.suppress(OSError):
        os.remove(logs_path(log_id))


async def _has_exited_within(process: subprocess.Popen, timeout: float) -> bool:
    """Wait for a process to exit without blocking the event loop.

    Returns:
        Whether the process exited before `timeout` seconds passed.
    """
    deadline = time.monotonic() + timeout
    while process.poll() is None:
        if time.monotonic() >= deadline:
            return False
        await asyncio.sleep(_PROCESS_EXIT_POLL_INTERVAL_SECONDS)
    return True


def evict_oldest_inactive_bot(running_bots: Dict[str, "BotSession"]) -> None:
    """Terminate the least recently active running bot if inactive long enough.

    Only bots in RUNNING status without a live lease are eviction candidates.
    QUEUED bots are excluded because they have not yet had a chance to serve
    traffic, and leased bots because something still uses them.

    Args:
        running_bots: The current mapping of deployment IDs to bot sessions.

    Raises:
        NoFreeSlotError: If every running or starting bot holds a live lease.
        AllBotsRecentlyActiveError: If no unleased running bot has been
            inactive for at least the configured minimum inactive time.
    """
    min_inactive_before_eviction = timedelta(
        milliseconds=config.MODEL_INACTIVE_AFTER_MS
    )
    now = datetime.now(timezone.utc)
    alive_bots = [
        bot for bot in running_bots.values() if bot.is_status_indicating_alive()
    ]
    if alive_bots and all(_has_live_lease(bot, now) for bot in alive_bots):
        raise NoFreeSlotError("Every running deployment is leased.")
    candidates = [
        bot
        for bot in alive_bots
        if bot.status == BotSessionStatus.RUNNING and not _has_live_lease(bot, now)
    ]
    if not candidates:
        raise AllBotsRecentlyActiveError("No running bots are available for eviction.")

    oldest = min(candidates, key=lambda bot: bot.last_active_at)
    if now - oldest.last_active_at < min_inactive_before_eviction:
        raise AllBotsRecentlyActiveError(
            f"All running bots have been active within the last "
            f"{min_inactive_before_eviction}."
        )

    terminate_bot(oldest)
    structlogger.info(
        "model_runner.bot_evicted",
        deployment_id=oldest.deployment_id,
        last_active_at=oldest.last_active_at.isoformat(),
    )


def _has_live_lease(bot: BotSession, now: datetime) -> bool:
    """Return whether any of the bot's leases has not expired at ``now``."""
    return any(
        not is_lease_expired(lease, bot.last_active_at, now)
        for lease in bot.leases.values()
    )
