from __future__ import annotations

import logging
import os
import sys
import warnings
from collections.abc import Iterator
from contextlib import contextmanager

from mistralai.vibe_agents._internal.replay_safe_logging import console_processors as _local_sdk_console_processors

# Quiets the framework's log noise for SDK use. The SDK is a library, so `quiet_framework_loggers()`,
# which every SDK import runs, changes no process-wide logging state the host owns: not the root logger,
# its handlers, filters or level, and not structlog's configuration. It only raises the level of named
# framework loggers that the host left unset, and filters known noise on those loggers. Only
# logging/os/sys/warnings, the SDK's logger module (structlog) and Authlib's small deprecate module are
# imported here, so the `agents` CLI imports this module without loading the SDK.
# `route_structlog_to_stdlib()`, `show_worker_warnings()` and `set_up_worker_logging()` configure logging for
# the whole process, so only code that owns the process calls them: the `agents` CLI and a worker. AGENTS_SDK_DEBUG=1
# disables the quieting and makes the SDK's and the Harness's own loggers print every event.

DEBUG_ENV = "AGENTS_SDK_DEBUG"


def debug_enabled() -> bool:
    return bool(os.environ.get(DEBUG_ENV))


# The INFO chatter an SDK caller never wants. Named individually (verified by capturing one local
# run) rather than by parent namespace, so any unlisted logger's warnings/errors still surface.
QUIET_WARNING = (
    "kazekit.feature_flags.feature_flag_service",
    "kazekit.feature_flags.feature_flag_service_factory",
)
# Fully silenced: the WARNING/ERROR a non-Temporal (local) run unavoidably emits because there is
# no activity context to publish events into, plus the benign OTel context-detach race.
QUIET_CRITICAL = (
    "mistralai.workflows.core._events.event_context",
    "mistralai.workflows.core._events.event_utils",
    "opentelemetry.context",
)
# Records that a per-logger level cannot catch without hiding the logger's other records; dropped by
# message.
DROP_MESSAGES = (
    "Failed to detach context",
    "Configuration loaded",
    "Workflow registered WITHOUT versioning behavior",
    # SDK agents always run enforce_determinism=False (their loop is nondeterministic by design), so
    # this warning fires on every serve/deploy and is expected noise, not a signal.
    "Workflow registered with determinism enforcement disabled",
)

# The loggers that emit DROP_MESSAGES. A filter on the emitting logger runs before any handler, so
# the records are dropped whatever handlers the host or the worker sets up.
NOISY_LOGGERS = (
    "mistralai.workflows.core.config.config",
    "mistralai.workflows.core.definition._workflow_preparation",
    "mistralai.workflows.core.workflow",
    "opentelemetry.context",
)

_quieted = False


class _DropNoise(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        message = record.getMessage()
        return not any(drop in message for drop in DROP_MESSAGES)


def quiet_framework_loggers() -> None:
    # Raise the noisy loggers by NAME only, and filter their known noise by message. A level the host
    # already set on one of them stays. Idempotent.
    global _quieted
    if _quieted:
        return
    _quieted = True
    if debug_enabled():
        # AGENTS_SDK_DEBUG=1 asks for every SDK log line. Only the SDK's and the Harness's loggers change: until
        # the process configures structlog, they print every event to stdout, as structlog does by default.
        # Imported only here, because the Harness is not light to import.
        from mistralai.vibe.harness.runtime import logging as harness_logging  # noqa: PLC0415
        from mistralai.vibe_agents._internal import replay_safe_logging  # noqa: PLC0415

        harness_logging.print_every_event_until_configured()
        replay_safe_logging.print_every_event_until_configured()
        return
    for names, level in ((QUIET_WARNING, logging.WARNING), (QUIET_CRITICAL, logging.CRITICAL)):
        for name in names:
            logger = logging.getLogger(name)
            if logger.level == logging.NOTSET:
                logger.setLevel(level)
    noise_filter = _DropNoise()
    # A filter on the emitting logger runs before any handler, so it applies whatever handlers the
    # host has, also when it has none yet (the record then goes to logging's last-resort handler).
    for name in NOISY_LOGGERS:
        logging.getLogger(name).addFilter(noise_filter)
    _ignore_authlib_httpx_deprecation()


@contextmanager
def sdk_imports() -> Iterator[None]:
    """Import SDK modules in this block: Temporal's sandbox passes them through, and the framework loggers are quiet.

    SDK users import the SDK from workflow modules, so the whole import closure is passed through Temporal's
    sandbox. Every public entry point of the SDK, including a direct submodule import, imports through here.
    """
    import temporalio.workflow  # noqa: PLC0415

    with temporalio.workflow.unsafe.imports_passed_through():
        quiet_framework_loggers()
        yield


def route_structlog_to_stdlib() -> None:
    """Send structlog events through the stdlib logger of the same name, unless the process configured structlog.

    This changes structlog's process-wide configuration, so only code that owns the process calls it.
    The stdlib levels then apply to structlog events too, and the console renderer formats them. The
    configuration caches no logger, so a later `structlog.configure()` replaces it everywhere. Under
    AGENTS_SDK_DEBUG=1 it does nothing, as before: the SDK's loggers print every event, and a worker's
    framework sets up its own logging.
    """
    import structlog  # noqa: PLC0415

    if debug_enabled() or structlog.is_configured():
        return
    structlog.configure(
        processors=_local_sdk_console_processors(),
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=False,
    )


def worker_logging_requested() -> bool:
    """Whether the worker's environment sets `LOG_LEVEL` or `LOG_FORMAT`, as the Workflows SDK reads them.

    `agents serve` then logs as a deployed worker does (`set_up_worker_logging()`), and otherwise prints only
    warnings. The Workflows SDK reads these names in any case, from the environment and from the `.env` file of
    the current directory, so this reads them with its settings' configuration rather than from `os.environ`.
    It reads only these two, as text, so no other setting's warning prints before logging is set up. A value the
    worker cannot use, such as `LOG_LEVEL=info`, still counts as set: serve then stops with the Workflows SDK's
    validation error, as `agents run-worker` does, rather than ignoring it. An empty value, or `null`, counts as
    unset.
    """
    # Imported here: this module stays light for the `agents` CLI.
    from pydantic_settings import BaseSettings  # noqa: PLC0415

    from mistralai.workflows.core.config.config import CommonConfig  # noqa: PLC0415

    class _LogSettings(BaseSettings):
        model_config = CommonConfig.model_config

        log_level: str | None = None
        log_format: str | None = None

    settings = _LogSettings()
    return bool(settings.log_level or settings.log_format)


def set_up_worker_logging() -> None:
    """Set up logging in a worker process the SDK runs: `agents run-worker`, `agents run-shared-worker`,
    `Agent.run_worker()`, and `agents serve` when `worker_logging_requested()`.

    The Workflows SDK's own setup runs first, as `mistralai.workflows.run_worker()` runs it in any worker: the worker
    logs at `LOG_LEVEL` in `LOG_FORMAT` (INFO, console by default), and a logging setup the host made itself wins. It
    must run before anything configures structlog, `route_structlog_to_stdlib()` included: the Workflows SDK skips
    its setup once structlog is configured, so the root logger stays at WARNING and every INFO line is lost.
    `show_worker_warnings()` then runs; it changes nothing once the Workflows SDK installed its console handler.
    """
    quiet_framework_loggers()
    # Imported here: this module stays light for the `agents` CLI.
    from mistralai.workflows.core.config.config import setup_default_logging  # noqa: PLC0415

    setup_default_logging()
    show_worker_warnings()


def show_worker_warnings() -> None:
    """Print WARNING and higher log records to stderr in a worker process.

    Only a worker entry point calls this: the worker owns its process. `agents serve` calls it on its own when
    neither `LOG_LEVEL` nor `LOG_FORMAT` is set, so a local run prints only warnings; any other worker calls it
    through `set_up_worker_logging()`. It first sends structlog events through the stdlib logging module, as the
    `agents` CLI does (`route_structlog_to_stdlib()`). Under `agents serve`, the Workflows SDK then skips its own
    logging setup and installs no console handler, so Python prints warnings only through its last-resort handler
    until a handler exists, and that stops as soon as the worker adds the OpenTelemetry log handler to the root
    logger. Without this handler, a worker's warnings and its terminal errors, such as a failed tool Hook or a
    refused worker start, reach no terminal. The format matches the last-resort handler. If a root handler already
    writes to the console, no handler is added, so no line prints twice.
    """
    route_structlog_to_stdlib()
    root = logging.getLogger()
    consoles = (sys.stderr, sys.stdout)
    if any(getattr(handler, "stream", None) in consoles for handler in root.handlers):
        return
    handler = logging.StreamHandler()
    handler.setLevel(logging.WARNING)
    handler.addFilter(_DropNoise())
    root.addHandler(handler)


def _ignore_authlib_httpx_deprecation() -> None:
    # Authlib >= 1.8 warns when its httpx integration is imported without `httpx2` installed
    # (authlib/integrations/httpx_client/_compat.py), and `mistralai.extra.mcp.auth` imports it on
    # every SDK load. The user cannot act on it. Authlib installs an "always" filter for its warning
    # class when authlib.deprecate is first imported (authlib/deprecate.py), so import it first:
    # a filter added after it takes precedence. Only this message is ignored; other Authlib
    # deprecations still surface.
    from authlib.deprecate import AuthlibDeprecationWarning  # type: ignore[import-untyped]  # noqa: PLC0415

    warnings.filterwarnings("ignore", message="The httpx module is deprecated", category=AuthlibDeprecationWarning)
