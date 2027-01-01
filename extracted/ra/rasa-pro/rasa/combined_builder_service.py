"""Start the model service and the builder in one process, on one port.

`python -m rasa.combined_builder_service` serves the model service routes under
its usual prefix (`/modelservice`) and the builder routes under
`/builderservice`, for Studio 2.0. `python -m rasa.model_service` and
`python -m rasa.builder.main` still start each service alone.

The builder's settings follow the model service settings unless the operator
sets them in the environment. They are passed to the builder when it is added
to the app, so this module never writes them to the environment.
"""

import asyncio
import math
import os
from pathlib import Path
from typing import Optional

import structlog
from sanic import Sanic

import rasa.model_service
from rasa.builder.config import BuilderSettings, resolve_builder_api_path
from rasa.core.utils import list_routes
from rasa.model_manager import config as model_config
from rasa.model_manager import model_api
from rasa.model_manager.provider_settings_pull import ProviderSettingsPuller
from rasa.shared.utils.cli import print_error_and_exit
from rasa.utils.cors import configure_cors
from rasa.utils.sanic_error_handler import register_custom_sanic_error_handler

structlogger = structlog.get_logger()

BUILDER_URL_PATH = "/builderservice"
BUILDER_DIRECTORY_NAME = "builder"
COMBINED_STREAM_EVENT_TIMEOUT_SECONDS = 240.0
BUILDER_WORKSPACES_ROOT_ENV = "BUILDER_WORKSPACES_ROOT"
STREAM_EVENT_TIMEOUT_ENV = "COPILOT_V2_STREAM_EVENT_TIMEOUT"

_APP_NAME = "RasaCombinedBuilderService"
_INTERNAL_HOST = "127.0.0.1"
_COPILOT_DATABASE_FILE_NAME = "copilot.db"
_WORKSPACES_FOLDER_NAME = "workspaces"
_RESPONSE_TIMEOUT_MARGIN_SECONDS = 30


def _operator_value(name: str) -> Optional[str]:
    """Return the value the operator set for `name`, or None when it is unset.

    An empty or blank value counts as unset: deployment templates often render
    an unset value as an empty string.
    """
    value = os.getenv(name, "").strip()
    return value or None


def _builder_directory() -> Path:
    """Return the builder's folder in the model service working directory."""
    return (
        Path(model_config.SERVER_BASE_WORKING_DIRECTORY).absolute()
        / BUILDER_DIRECTORY_NAME
    )


def combined_builder_settings() -> BuilderSettings:
    """Return the settings the builder uses inside the combined service.

    Each value the operator set in the environment wins. Otherwise the value
    follows the model service settings: its port and path prefix for the
    internal addresses, and its working directory, made absolute, for the
    builder's database.

    Returns:
        The builder settings.
    """
    internal_url = f"http://{_INTERNAL_HOST}:{model_config.SERVER_PORT}"
    model_service_prefix = rasa.model_service.url_prefix_from_base_url().strip("/")
    operator_internal_url = _operator_value("BUILDER_INTERNAL_URL")
    return BuilderSettings(
        api_path=resolve_builder_api_path(
            os.getenv("BUILDER_API_PATH"), BUILDER_URL_PATH
        ),
        internal_url=(
            operator_internal_url.rstrip("/") if operator_internal_url else internal_url
        ),
        model_service_url=(
            _operator_value("MODEL_SERVICE_URL")
            or f"{internal_url}/{model_service_prefix}"
        ),
        copilot_history_sqlite_path=(
            _operator_value("COPILOT_HISTORY_SQLITE_PATH")
            or str(_builder_directory() / _COPILOT_DATABASE_FILE_NAME)
        ),
        stream_event_timeout=_stream_event_timeout(),
    )


def _stream_event_timeout() -> float:
    """Return the Copilot stream event timeout in seconds.

    Returns:
        `COPILOT_V2_STREAM_EVENT_TIMEOUT` when the operator set it, else
        `COMBINED_STREAM_EVENT_TIMEOUT_SECONDS`.

    Exits the process with an error message when the operator's value is not a
    finite number of seconds above zero.
    """
    operator_timeout = _operator_value(STREAM_EVENT_TIMEOUT_ENV)
    if operator_timeout is None:
        return COMBINED_STREAM_EVENT_TIMEOUT_SECONDS
    try:
        timeout_seconds = float(operator_timeout)
    except ValueError:
        timeout_seconds = math.nan
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        print_error_and_exit(
            f"{STREAM_EVENT_TIMEOUT_ENV} must be a number of seconds above zero, "
            f"but it is '{operator_timeout}'."
        )
    return timeout_seconds


def combined_workspaces_root() -> str:
    """Return the folder holding one sub-folder per agent.

    Returns:
        `BUILDER_WORKSPACES_ROOT` when the operator set it, else the
        `workspaces` folder in the builder's folder.
    """
    return _operator_value(BUILDER_WORKSPACES_ROOT_ENV) or str(
        _builder_directory() / _WORKSPACES_FOLDER_NAME
    )


def create_app(
    workspaces_root: str, settings: Optional[BuilderSettings] = None
) -> Sanic:
    """Create one Sanic app serving the model service and the builder routes.

    The custom error handler is registered first: Sanic drops the builder
    blueprint's exception handlers if the handler is replaced after the
    blueprint is registered.

    Sanic's response timeout is raised above the Copilot stream event timeout.
    Otherwise Sanic closes a slow Copilot request before the builder's own
    deadline fires, and the client sees a cut connection instead of an error.
    The setting is app-wide, so it also applies to the model service routes.

    Args:
        workspaces_root: Folder holding one sub-folder per agent.
        settings: The builder settings; `combined_builder_settings()` when
            omitted.

    Returns:
        The configured app.
    """
    from rasa.builder.main import add_builder_to_app

    if settings is None:
        settings = combined_builder_settings()

    app = Sanic(_APP_NAME)
    register_custom_sanic_error_handler(app)
    app.config.RESPONSE_TIMEOUT = max(
        app.config.RESPONSE_TIMEOUT,
        settings.stream_event_timeout + _RESPONSE_TIMEOUT_MARGIN_SECONDS,
    )

    if not model_config.CORS_ORIGINS:
        structlogger.warning(
            "combined_builder_service.cors_origins_missing",
            event_info=(
                "CORS_ORIGINS is not set, so this service allows no cross-origin "
                "browser calls. The builder needs none for Studio: only Studio's "
                "backend calls it, inside the cluster."
            ),
        )
    configure_cors(app, model_config.CORS_ORIGINS)

    _add_provider_settings_pull(app)
    rasa.model_service.add_model_service_to_app(app)
    add_builder_to_app(app, workspaces_root, settings)

    return app


def _add_provider_settings_pull(app: Sanic) -> None:
    """Pull the provider settings from Studio while the app runs.

    The first pull is awaited before the server starts. The model service
    creates its warm processes after the server started, so they inherit the
    settings Studio holds.
    """
    puller = ProviderSettingsPuller(model_api.running_bots)

    @app.before_server_start
    async def start_provider_settings_pull(
        app: Sanic, loop: asyncio.AbstractEventLoop
    ) -> None:
        await puller.start()

    @app.before_server_stop
    async def stop_provider_settings_pull(
        app: Sanic, loop: asyncio.AbstractEventLoop
    ) -> None:
        await puller.stop()


def _refuse_studio_v1_prefix() -> None:
    """Exit when the model service is set up for Studio 1.x."""
    prefix = rasa.model_service.url_prefix_from_base_url().strip("/")
    if prefix == model_config.STUDIO_V1_PATH_PREFIX:
        print_error_and_exit(
            f"The combined builder service is for Studio 2.0 only, but "
            f"RASA_MODEL_SERVER_BASE_URL uses the Studio 1.x path "
            f"'/{model_config.STUDIO_V1_PATH_PREFIX}'. Start the model service "
            f"alone with `python -m rasa.model_service` instead."
        )


def _create_builder_folders(workspaces_root: str) -> None:
    """Create the agent workspaces folder and the folders above it.

    The builder creates its own database folder when it is added to the app.
    """
    Path(workspaces_root).mkdir(parents=True, exist_ok=True)


def main() -> None:
    """Start the combined model service and builder server.

    Exits the process with an error message on the Studio 1.x prefix, on an
    invalid license or model storage setting, or when the tool server does not
    start.
    """
    import rasa.utils.licensing
    from rasa.builder import logging_utils as builder_logging_utils
    from rasa.builder import main as builder_main

    builder_main.setup_logging()
    # The model service writes its own lines in this process; the Copilot's
    # log buffer must not show them as the builder's.
    builder_logging_utils.collect_builder_lines_only()

    _refuse_studio_v1_prefix()

    rasa.utils.licensing.validate_license_from_env()

    rasa.model_service.prepare_model_service()

    workspaces_root = combined_workspaces_root()
    _create_builder_folders(workspaces_root)

    builder_main.setup_builder_process()

    app = create_app(workspaces_root)

    try:
        builder_main.start_tool_server(workspaces_root)
    except RuntimeError as error:
        print_error_and_exit(f"The builder tool server did not start: {error}")

    list_routes(app)

    structlogger.info(
        "combined_builder_service.starting_server",
        host=model_config.SERVER_HOST,
        port=model_config.SERVER_PORT,
    )
    app.run(
        host=model_config.SERVER_HOST,
        port=model_config.SERVER_PORT,
        single_process=True,
        motd=False,
    )


if __name__ == "__main__":
    main()
