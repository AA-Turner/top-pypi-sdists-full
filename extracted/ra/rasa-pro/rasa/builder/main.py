#!/usr/bin/env python3
"""Main entry point for the prompt-to-bot service."""

import asyncio
import logging
import os
import socket
import sys
import threading
import time
from pathlib import Path
from typing import Any, FrozenSet, Optional

import structlog
from sanic import Blueprint, HTTPResponse, Request, Sanic
from sanic_openapi.openapi3.blueprint import blueprint_factory

import rasa.telemetry
from rasa.builder import config
from rasa.builder.config import BuilderSettings, apply_builder_settings
from rasa.builder.constants import (
    BUILDER_AUTH_POLICY_SLOT,
    BUILDER_SERVICE_TOKEN_AUDIENCE,
)
from rasa.builder.copilot.registry import check_registry_at_startup
from rasa.builder.logging_utils import (
    attach_request_id_processor,
    collecting_logs_processor,
    collecting_validation_logs_processor,
    log_request_end,
    log_request_start,
    mark_builder_code,
    mark_builder_request,
)
from rasa.builder.service import bp, job_runner_for_app
from rasa.builder.workspace import WorkspaceManager
from rasa.core.channels.inspector import InspectorInputChannel
from rasa.core.channels.rest import RestInput
from rasa.model_manager.auth import AuthPolicy, policy_from_app, studio_token_verifier
from rasa.model_manager.config import studio_jwks_url, studio_token_issuer
from rasa.model_manager.warm_rasa_process import warmup
from rasa.utils.common import configure_logging_and_warnings
from rasa.utils.cors import configure_cors
from rasa.utils.log_utils import configure_structlog
from rasa.utils.sanic_error_handler import register_custom_sanic_error_handler
from rasa.utils.secret_masking import secrets_to_references_in_data

structlogger = structlog.get_logger()


def setup_logging() -> None:
    """Setup logging configuration."""
    log_level = logging.DEBUG

    configure_logging_and_warnings(
        log_level=log_level,
        logging_config_file=None,
        warn_only_once=True,
        filter_repeated_logs=True,
    )

    configure_structlog(
        log_level,
        include_time=True,
        additional_processors=[
            attach_request_id_processor,
            collecting_logs_processor,
            collecting_validation_logs_processor,
        ],
    )


def setup_input_channel() -> InspectorInputChannel:
    """Setup the input channel for chat interactions."""
    inspector_credentials = config.get_default_credentials().get(
        InspectorInputChannel.name()
    )
    return InspectorInputChannel.from_credentials(credentials=inspector_credentials)


def setup_openapi_blueprint() -> Blueprint:
    """Return the Swagger UI blueprint with uniquely named static routes."""
    # sanic-openapi 21.12 (last release) calls Blueprint.static() twice without
    # `name=`, so both routes are named "openapi.static". Sanic rejects
    # duplicate route names since 23.3, which aborts startup:
    # https://github.com/sanic-org/sanic/issues/2674
    oas3_blueprint = blueprint_factory()
    oas3_blueprint._future_statics = {
        static._replace(name=f"{static.name}_{index}")
        for index, static in enumerate(oas3_blueprint._future_statics)
    }
    return oas3_blueprint


def _blueprint_of(request: Request) -> Optional[str]:
    """Return the name of the blueprint that owns the matched route, if any."""
    if request.route is None:
        return None
    # Sanic names blueprint routes "<app>.<blueprint>.<handler>".
    name_parts = request.route.name.split(".")
    return name_parts[1] if len(name_parts) > 2 else None


def setup_middleware(app: Sanic, builder_blueprints: FrozenSet[str]) -> None:
    """Log requests to the builder's routes and tag them with a correlation id.

    The middleware is added to the app, so each app gets it exactly once, but
    it only acts on routes of the blueprints the builder registered: its API,
    its OpenAPI docs and its chat webhooks. Routes another service added to
    the same app, such as the model service, are left untouched.

    Args:
        app: The app the builder was added to.
        builder_blueprints: Names of the blueprints the builder registered.
    """

    @app.middleware("request")
    async def log_request(request: Request) -> None:
        if _blueprint_of(request) in builder_blueprints:
            mark_builder_request(request)
            request.ctx._start_time = log_request_start(request)

    @app.middleware("response")
    async def log_response(request: Request, response: HTTPResponse) -> None:
        start = getattr(request.ctx, "_start_time", None)
        if start is None:
            return
        try:
            correlation_id = getattr(request.ctx, "correlation_id", None)
            if correlation_id:
                response.headers["X-Correlation-Id"] = correlation_id
            log_request_end(request, response, start)
        except Exception:
            # Logging must never break the response.
            pass


def _secrets_to_references_for_langfuse(*, data: Any, **kwargs: Any) -> Any:
    """Replace stored secret values with their names before Langfuse stores data.

    Model calls already carry references, but ``@observe`` spans record their
    arguments as the user typed them, so a pasted key would reach Langfuse.
    """
    return secrets_to_references_in_data(data)


def setup_langfuse() -> None:
    """Setup langfuse configuration.

    No ``tracer_provider`` is passed, so the SDK attaches its span processor to
    the global OpenTelemetry provider — which is what lets Copilot v2's
    pydantic-ai spans reach Langfuse without an adapter. ``should_export_span``
    also keeps Rasa's own spans, which SDK v4 would otherwise drop.

    Note for any future move to an isolated provider: the SDK's ``shutdown``
    force-flushes ``get_tracer_provider()`` — the *global* one — not whichever
    provider it was constructed with. Passing an isolated provider therefore
    needs its own explicit ``force_flush`` on shutdown, or the last batch of
    Copilot spans is dropped.
    """
    from rasa.builder.telemetry.langfuse_integration.langfuse_compat import (
        require_langfuse,
        should_export_span,
    )
    from rasa.tracing.constants import (
        LANGFUSE_ENV_VAR_PUBLIC_KEY,
        LANGFUSE_ENV_VAR_SECRET_KEY,
    )

    require_langfuse()

    from langfuse import Langfuse  # noqa: TID251

    public_key = config.LANGFUSE_PUBLIC_KEY
    secret_key = config.LANGFUSE_SECRET_KEY

    Langfuse(
        public_key=public_key,
        secret_key=secret_key,
        base_url=config.LANGFUSE_HOST,
        additional_headers={
            config.DEPLOYMENT_STACK_HEADER_NAME: config.DEPLOYMENT_STACK
        },
        environment=config.DEPLOYMENT_STACK or config.LANGFUSE_DEFAULT_ENVIRONMENT,
        mask=_secrets_to_references_for_langfuse,
        should_export_span=should_export_span,
    )

    # Soft paths (``@observe``, ``with_langfuse``) gate on these env vars.
    # The keys come from `config`, which differs from the environment only after
    # `apply_proxy_url` ran (`rasa tools run`) — export them so tracing stays on.
    if public_key:
        os.environ[LANGFUSE_ENV_VAR_PUBLIC_KEY] = public_key
    if secret_key:
        os.environ[LANGFUSE_ENV_VAR_SECRET_KEY] = secret_key


async def attach_auth_policy(app: Sanic) -> None:
    """Attach the Studio access-token check that `require_studio_auth` uses."""
    if policy_from_app(app, BUILDER_AUTH_POLICY_SLOT) is not None:
        return
    token_issuer = studio_token_issuer()
    jwks_url = studio_jwks_url()
    if token_issuer is None or jwks_url is None:
        structlogger.warning(
            "builder.auth.not_configured",
            event_info=(
                "STUDIO_AUTH_URL is not set. Routes that require Studio auth "
                "will return 503."
            ),
        )
        return
    policy = AuthPolicy(
        "studio",
        rest_verifier=studio_token_verifier(
            token_issuer, jwks_url, (BUILDER_SERVICE_TOKEN_AUDIENCE,)
        ),
        socket_verifier=None,
        token_audience=BUILDER_SERVICE_TOKEN_AUDIENCE,
    )
    setattr(app.ctx, BUILDER_AUTH_POLICY_SLOT, policy)


async def close_auth_policy(app: Sanic) -> None:
    """Close the Studio access-token check."""
    policy = policy_from_app(app, BUILDER_AUTH_POLICY_SLOT)
    if policy is not None and policy.rest_verifier is not None:
        await policy.rest_verifier.close()


def create_app(workspaces_root: str) -> Sanic:
    """Create and configure the standalone builder Sanic app.

    Args:
        workspaces_root: Folder holding one sub-folder per agent.

    Raises:
        RegistryConfigError: If the Copilot model registry is invalid.
    """
    app = Sanic("BotBuilderService")
    # Must precede `app.blueprint(bp)`: registering a blueprint adds its
    # exception handlers to the current error handler, and replacing the
    # handler afterwards silently drops them (400/409s become 500s).
    register_custom_sanic_error_handler(app)

    # Basic app configuration
    app.config.REQUEST_TIMEOUT = 60  # 1 minute timeout

    add_builder_to_app(app, workspaces_root)

    configure_cors(app, cors_origins=config.CORS_ORIGINS)

    return app


def add_builder_to_app(
    app: Sanic, workspaces_root: str, settings: Optional[BuilderSettings] = None
) -> None:
    """Register the builder's routes, context and listeners on an existing app.

    The caller owns the app: its error handler, request timeout and CORS. Set
    the error handler before calling this, because Sanic drops the builder
    blueprint's exception handlers when the handler is replaced afterwards.

    Args:
        app: The Sanic app to add the builder to.
        workspaces_root: Folder holding one sub-folder per agent.
        settings: Settings the builder uses for the rest of the process. When
            omitted, the builder keeps the ones it read from the environment.
            Start the tool server only after this call, because it reads them.

    Raises:
        RegistryConfigError: If the Copilot model registry is invalid.
    """
    if settings is not None:
        apply_builder_settings(settings)
    check_registry_at_startup()

    structlogger.debug(
        "builder.main.add_builder_to_app",
        workspaces_root=workspaces_root,
        api_path=config.BUILDER_API_PATH,
        rasa_version=rasa.__version__,
    )

    Path(config.COPILOT_HISTORY_SQLITE_PATH).parent.mkdir(parents=True, exist_ok=True)

    app.ctx.workspace_manager = WorkspaceManager(Path(workspaces_root))

    # Set up input channel and store in app context
    app.ctx.input_channel = setup_input_channel()

    # The builder never loads an agent in its own process, so this stays None
    # and every reader (routes, channels, license checks) sees "no agent loaded".
    app.ctx.agent = None

    blueprints_before_builder = set(app.blueprints)

    # Register the blueprint
    app.blueprint(bp, url_prefix=config.BUILDER_API_PATH)

    # OpenAPI docs
    app.blueprint(setup_openapi_blueprint())
    app.config.API_TITLE = "Bot Builder API"
    app.config.API_VERSION = rasa.__version__
    app.config.API_DESCRIPTION = (
        "API for building conversational AI bots from prompts and templates. "
        "The API allows to change the assistant and retrain it with new data."
    )

    # Register input channel webhooks
    from rasa.core import channels

    channels.channel.register(
        [app.ctx.input_channel, RestInput()], app, route="/webhooks/"
    )

    setup_middleware(app, frozenset(set(app.blueprints) - blueprints_before_builder))
    app.before_server_start(attach_auth_policy)
    app.after_server_stop(close_auth_policy)

    @app.before_server_start
    async def recover_interrupted_jobs(
        app: Sanic, loop: asyncio.AbstractEventLoop
    ) -> None:
        """Interrupt the jobs a stopped service left running, before any request."""
        await job_runner_for_app(app).recover_after_restart()

    # Build the Mantle docs retriever once at startup so it lives for the whole
    # service session. It feeds the copilot's doc-search tool, which reads this
    # process-wide singleton.
    @app.after_server_start
    async def init_retrieval_on_startup(
        app: Sanic, loop: asyncio.AbstractEventLoop
    ) -> None:
        """Build the document retriever once when the server starts."""
        try:
            from rasa.builder.copilot.pydantic_ai.document_search import (
                get_retriever,
            )

            get_retriever()
            structlogger.info("Document retriever initialized on server startup")
        except Exception as e:
            structlogger.warning(
                "Failed to initialize document retriever on server startup",
                error=str(e),
            )

    # Flush buffered Langfuse spans while the process is still healthy. The SDK
    # registers its own ``atexit`` hook, so this is not the only safety net —
    # but that one runs during interpreter teardown, where module state may
    # already be gone and failures are swallowed silently. Doing it here, on a
    # live event loop, makes the flush observable and its failures loggable.
    # ``shutdown`` unregisters the atexit hook, so the work is never repeated.
    #
    # ``after_server_stop`` rather than ``before_server_stop``: Sanic runs
    # before_stop -> cleanup -> after_stop -> loop.close, so this is the latest
    # hook that still has a live event loop to await on — the most spans
    # possible have been ended, and ``asyncio.to_thread`` still works.
    @app.after_server_stop
    async def shutdown_langfuse(app: Sanic, loop: asyncio.AbstractEventLoop) -> None:
        """Flush pending Langfuse spans and stop its exporter threads."""
        from rasa.builder.telemetry.langfuse_integration.langfuse_compat import (
            with_langfuse,
        )

        with with_langfuse() as langfuse_module:
            if langfuse_module is None:
                return
            try:
                # force_flush + joining the exporter threads is blocking work;
                # keep it off the event loop.
                await asyncio.to_thread(langfuse_module.get_client().shutdown)
                structlogger.debug("bot_builder.langfuse.shutdown.done")
            except Exception as exc:
                # Losing buffered traces is not worth failing a shutdown over.
                structlogger.warning(
                    "bot_builder.langfuse.shutdown.failed",
                    error_type=type(exc).__name__,
                )


def _wait_for_port(
    host: str, port: int, timeout: float, poll_interval: float = 0.1
) -> bool:
    """Wait until a port is accepting connections.

    Args:
        host: The host to connect to
        port: The port to check
        timeout: Maximum time to wait in seconds
        poll_interval: Time between connection attempts in seconds

    Returns:
        True if the port became available, False if timeout was reached
    """
    start_time = time.monotonic()
    while time.monotonic() - start_time < timeout:
        try:
            with socket.create_connection((host, port), timeout=1.0):
                return True
        except (OSError, socket.timeout):
            time.sleep(poll_interval)
    return False


def start_mcp_server(workspaces_root: str) -> None:
    """Start the MCP server in a background thread.

    The MCP server serves every agent workspace under `workspaces_root`: each
    tool call names the agent it acts on in its request `_meta`, and the server
    resolves that agent's folder for the call (see `_get_project_folder` in
    `rasa.builder.copilot.mcp_server.server`).

    Args:
        workspaces_root: Root folder holding one sub-folder per agent.
    """
    # This runs as the target of a new thread, which starts with a fresh
    # context, so the Copilot's tools would otherwise not count as builder code.
    mark_builder_code()
    try:
        structlogger.info(
            "builder.main.starting_mcp_server",
            event_info="Starting MCP server in background thread",
            host=config.MCP_SERVER_HOST,
            port=config.MCP_SERVER_PORT,
            workspaces_root=workspaces_root,
        )

        from rasa.builder.copilot.mcp_server.server import run_server

        # Tools call back into the builder at its internal address
        run_server(
            host=config.MCP_SERVER_HOST,
            port=config.MCP_SERVER_PORT,
            workspaces_root=workspaces_root,
            rasa_server_url=config.BUILDER_INTERNAL_URL,
        )

    except Exception as e:
        structlogger.error(
            "builder.main.mcp_server_startup_error",
            event_info="Failed to start MCP server",
            error=str(e),
        )


def setup_builder_process() -> None:
    """Set up the process-wide services the builder relies on.

    Covers telemetry, error reporting, Langfuse and the module warm-up. Call
    once per process, before the server starts.
    """
    rasa.telemetry.initialize_telemetry()
    # Frame locals would carry the license and model key into Sentry, and
    # its own scrubber only knows a few variable names.
    rasa.telemetry.initialize_error_reporting(private_mode=True)

    setup_langfuse()

    if config.HELLO_RASA_PROJECT_ID:
        # ensures long import times for modules are ahead of time
        warmup()


def start_tool_server(workspaces_root: str) -> None:
    """Start the MCP tool server in a background thread and wait until it listens.

    Args:
        workspaces_root: Root folder holding one sub-folder per agent.

    Raises:
        RuntimeError: If the tool server does not accept connections within
            `config.MCP_SERVER_STARTUP_TIMEOUT` seconds.
    """
    mcp_thread = threading.Thread(
        target=start_mcp_server,
        args=(workspaces_root,),
        daemon=True,
        name="mcp-server",
    )
    mcp_thread.start()

    # Wait for MCP server to be ready before starting Sanic
    structlogger.info(
        "builder.main.waiting_for_mcp_server",
        event_info="Waiting for MCP server to accept connections",
        host=config.MCP_SERVER_HOST,
        port=config.MCP_SERVER_PORT,
        timeout=config.MCP_SERVER_STARTUP_TIMEOUT,
    )

    if not _wait_for_port(
        config.MCP_SERVER_HOST,
        config.MCP_SERVER_PORT,
        config.MCP_SERVER_STARTUP_TIMEOUT,
    ):
        structlogger.error(
            "builder.main.mcp_server_startup_timeout",
            event_info="MCP server failed to start within timeout",
            host=config.MCP_SERVER_HOST,
            port=config.MCP_SERVER_PORT,
            timeout=config.MCP_SERVER_STARTUP_TIMEOUT,
        )
        raise RuntimeError(
            f"MCP server failed to start within "
            f"{config.MCP_SERVER_STARTUP_TIMEOUT}s timeout"
        )

    structlogger.info(
        "builder.main.mcp_server_ready",
        event_info="MCP server is ready to accept connections",
        host=config.MCP_SERVER_HOST,
        port=config.MCP_SERVER_PORT,
    )


def main(workspaces_root: Optional[str] = None) -> None:
    """Main entry point.

    Args:
        workspaces_root: Folder holding one sub-folder per agent. A temporary
            folder is created when omitted.
    """
    try:
        # Setup logging
        setup_logging()

        setup_builder_process()

        if not workspaces_root:
            import tempfile

            workspaces_root = tempfile.mkdtemp(prefix="rasa_builder_")

        start_tool_server(workspaces_root)

        # Create and configure app
        app = create_app(workspaces_root)

        # Run the service
        structlogger.info(
            "service.starting",
            host=config.BUILDER_SERVER_HOST,
            port=config.BUILDER_SERVER_PORT,
        )

        app.run(
            host=config.BUILDER_SERVER_HOST,
            port=config.BUILDER_SERVER_PORT,
            single_process=True,
            motd=False,
        )

    except KeyboardInterrupt:
        print("\nService stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"Failed to start service: {e}")
        sys.exit(1)


if __name__ == "__main__":
    workspaces_root = sys.argv[1] if len(sys.argv) > 1 else None
    main(workspaces_root)
