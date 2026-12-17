# Copyright © 2026 Contrast Security, Inc.
# See https://www.contrastsecurity.com/enduser-terms-0317a for more details.
from __future__ import annotations

import atexit
import sys
import sysconfig
import threading
import warnings
from contextlib import contextmanager
from contextvars import ContextVar
from os import environ
from typing import TYPE_CHECKING, Optional

from contrast_fireball import ServerInventory

import contrast
from contrast import AGENT_CURR_WORKING_DIR, __version__, import_hook, loader, policy_v2
from contrast.agent import (
    agent_lib,
    patch_controller,
    scope,
    sys_monitoring,
    thread_watcher,
)
from contrast.agent.assess import contrast_event
from contrast.agent.assess.rules.providers.enable import run_providers_in_thread
from contrast.agent.assess.sampling import SamplerConfig, update_sampler_config
from contrast.agent.exclusions import Exclusions
from contrast.agent.framework import UNKNOWN_FRAMEWORK, Framework
from contrast.agent.inventory.library_reader import LibraryReader
from contrast.agent.policy import registry_v2
from contrast.agent.settings import Settings
from contrast.patches import gunicorn_patch
from contrast.reporting import fireball
from contrast.reporting.request_masker import RequestMasker
from contrast.utils import timer
from contrast.utils.configuration_utils import get_platform
from contrast.utils.decorators import fail_loudly, fail_quietly
from contrast.utils.exceptions.deprecation_warning import ContrastDeprecationWarning
from contrast.utils.locale import DEFAULT_ENCODING
from contrast.utils.loggers.logger import (
    configure_agent_logger,
    configure_syslog_logger,
    setup_basic_agent_logger,
    setup_security_logger,
)
from contrast.utils.namespace import Namespace
from contrast_rewriter import (
    initialize_rewriter_logger,
    initialize_rewriter_scope,
    is_rewriter_enabled,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from contrast.agent.policy.registry_v2 import EventHandler
    from contrast.agent.shields import PermissionReporter
    from contrast.configuration.agent_config import AgentConfig
    from contrast.reporting.fireball import Client


# NOTE: policy is currently loaded/generated on import. It is applied explicitly in
# policy/applicator.py
from contrast import policy  # noqa: F401

logger = setup_basic_agent_logger()
LOGS_SEPARATOR = "-" * 120

SHARED_WARNING_MESSAGE = """
For specific circumstances where explicit middleware configuration is still
required, set `agent.python.enable_automatic_middleware` to `false` in the
configuration file or set `CONTRAST__AGENT__PYTHON__ENABLE_AUTOMATIC_MIDDLEWARE=false`
in your environment to suppress this warning.

Please see the documentation for additional details:
    https://docs.contrastsecurity.com/en/python-middleware.html
"""

MIDDLEWARE_WITHOUT_SITECUSTOMIZE_WARNING = f"""
Explicit middleware configuration is no longer required or recommended. Instead,
users should run their application with the `contrast-python-run` command, which
automatically detects and enables framework-specific middleware.
{SHARED_WARNING_MESSAGE}
"""

NO_EXPLICIT_MIDDLEWARE_WARNING = f"""
Explicit middleware configuration is generally no longer necessary when using
the `contrast-python-run` command.
{SHARED_WARNING_MESSAGE}
"""

NO_SPECIFIC_MIDDLEWARE_WARNING = """
Using framework-specific middleware is no longer recommended for {}.
Use contrast.{}.ContrastMiddleware instead.
"""

PROTECT_MISMATCH_MESSAGE = (
    "Protect enabled in local config but disabled in Contrast UI. It is running."
)
ASSESS_MISMATCH_MESSAGE = (
    "Assess enabled in local config but disabled in Contrast UI. It is running."
)

if not contrast.telemetry_disabled():
    from contrast.agent.telemetry import Telemetry
else:
    Telemetry = None

Watcher = Optional  # A Watcher is a type that will watch config changes.


class module(Namespace):
    init_lock: threading.Lock = threading.Lock()
    sampling_cfg: Watcher[SamplerConfig] = None
    exclusions: Watcher[Exclusions] = None
    request_data_masker: Watcher[RequestMasker] = None
    event_handlers: dict[str, list[EventHandler]] = {}

    is_initialized = False
    id: int | None = None
    settings: Settings | None = None
    fireball_client: Client | None = None
    first_request_lock: threading.Lock = threading.Lock()
    first_request_claimed: bool = False
    assess_enabled: bool = False
    assess_tags = ""
    observe_enabled: bool = False
    profile_enabled: bool = False
    protect_enabled: bool = False
    shield_enabled: bool = False
    shield_permission_reporter: PermissionReporter | None = None

    automatic_middleware: ContextVar = ContextVar("automatic_middleware", default=False)

    deprecated_middleware: tuple[str, bool] | None = None

    configured_app_name: str | None = None
    configured_server_name: str | None = None

    # NOTE: these fields can be set prior to initialization
    framework: Framework = UNKNOWN_FRAMEWORK
    app_name: str | None = None


def is_runner_in_use() -> bool:
    return environ.get("CONTRAST_INSTALLATION_TOOL") == "CONTRAST_PYTHON_RUN"


def free_threading_available() -> bool:
    """
    Indicates if free-threading -could- be enabled, not whether or not it is actually
    enabled. The config option Py_GIL_DISABLED is slightly misleading.
    """
    if sys.version_info[:2] < (3, 13):
        return False
    return bool(sysconfig.get_config_var("Py_GIL_DISABLED"))


def free_threading_enabled() -> bool:
    """
    Indicates whether or not free-threading is actually enabled.
    """
    if sys.version_info[:2] < (3, 13):
        return False
    return not sys._is_gil_enabled()


@fail_quietly(return_value=False)
def jit_available() -> bool:
    """
    Indicates whether or not the JIT is built into this version of python.

    Potentially unreliable in 3.13.
    """
    if sys.version_info[:2] < (3, 13):
        return False
    if sys.version_info[:2] == (3, 13):
        return "_Py_JIT" in sysconfig.get_config_var("PY_CORE_CFLAGS")

    from sys import _jit

    return _jit.is_available()


@fail_quietly(return_value=False)
def jit_enabled() -> bool:
    """
    Indicates whether or not the JIT is currently enabled in this python process.

    Potentially unreliable in 3.13.
    """
    if sys.version_info[:2] < (3, 13):
        return False
    if sys.version_info[:2] == (3, 13):
        try:
            import _testinternalcapi
        except ImportError:
            return False

        get_optimizer = getattr(_testinternalcapi, "get_optimizer", lambda: None)
        return get_optimizer() is not None

    from sys import _jit

    return _jit.is_enabled()


def _log_environment(settings: Settings):
    """
    Log current working directory, python version and pip version
    """
    log_level = settings.config.get_option("agent.logger.level").value().upper()

    logger.info(
        "ENVIRONMENT",
        python_version=sys.version,
        agent_version=__version__,
        assess_enabled=module.assess_enabled,
        protect_enabled=module.protect_enabled,
        using_runner=is_runner_in_use(),
        using_rewriter=is_rewriter_enabled(),
        preinstrument_flag=patch_controller.is_preinstrument_flag_set(),
        using_sys_monitoring=sys_monitoring.is_enabled(),
        log_level=log_level,
        configured_application_name=module.configured_app_name,
        detected_application_name=module.app_name,
        detected_framework=module.framework,
        discovered_webserver=settings.server,
        cwd=AGENT_CURR_WORKING_DIR,
        executable=sys.executable,
        platform=get_platform(),
        free_threading_available=free_threading_available(),
        free_threading_enabled=free_threading_enabled(),
        jit_available=jit_available(),
        jit_enabled=jit_enabled(),
        default_encoding=DEFAULT_ENCODING,
        debug_info={"sys.argv": sys.argv} if log_level == "DEBUG" else None,
    )


def add_config_watchers(config: AgentConfig) -> None:
    """
    Adds all config watchers to the config object.
    """
    config.add_watcher(configure_agent_logger)
    config.add_watcher(configure_syslog_logger)
    config.add_watcher(set_modes)
    config.add_watcher(set_exclusions)
    config.add_watcher(set_data_masking)
    config.add_watcher(set_sampling)
    config.add_watcher(
        lambda cfg: agent_lib.initialize(cfg) if cfg["protect.enable"] else None
    )


def initialize_libraries(
    fireball_client: Client,
    *,
    analyze_libraries: bool,
    enable_shields: bool,
    preinstrument: bool,
    shield_definitions_file: str | None = None,
):
    """
    Read libraries from the application
    """
    path_finder = None
    if analyze_libraries or preinstrument:
        path_finder = import_hook.register_path_finder()
    if analyze_libraries or enable_shields:
        LibraryReader(
            fireball_client,
            analyze_libraries=analyze_libraries,
            enable_shields=enable_shields,
            shield_definitions_file=shield_definitions_file,
            path_finder=path_finder,
        ).start()


@fail_loudly("Unable to initialize Contrast Agent Settings.", return_value=False)
def initialize_settings():
    """
    Initialize agent settings.

    Returns True on settings being initialized and False if any failure.
    """
    module.settings = Settings()

    return True


def initialize_application(fireball_client: Client, settings: Settings) -> bool:
    if ui_settings := fireball_client.initialize_application(
        settings.config,
        server_type=settings.server_type,
    ):
        settings.apply_server_settings(ui_settings.get("server_settings", {}))
        settings.apply_application_settings(ui_settings.get("application_settings", {}))
        settings.apply_entitlements(ui_settings.get("application_settings", {}))
        settings.apply_identification(ui_settings.get("identification", {}))
        return True
    return False


def is_initialized() -> bool:
    return module.is_initialized


def get_settings():
    return module.settings


def _get_app_name(config: Mapping, app_name):
    if config and (config_name := config.get("application.name")):
        return config_name

    return app_name if app_name else "root"


def get_app_name():
    return module.configured_app_name or _get_app_name(
        module.settings.config, module.app_name
    )


def _get_server_name(config: Mapping):
    """
    Hostname of the server

    Default is socket.gethostname() or localhost
    """
    if config:
        return config.get("server.name")
    return None


def get_server_name():
    return module.configured_server_name or _get_server_name(module.settings.config)


def claim_first_request() -> bool:
    """
    Atomically claim the first request flag. Returns True if this call successfully
    claimed the first request (i.e., this is the first request), False otherwise.

    This ensures only one WebContext will ever be marked as the first request.
    """
    # Quick check without acquiring the lock
    if module.first_request_claimed:
        return False
    with module.first_request_lock:
        if module.first_request_claimed:
            # Another thread claimed it while we were waiting for the lock
            return False
        module.first_request_claimed = True
        return True


def set_modes(config: Mapping):
    module.assess_enabled = config["assess.enable"]
    module.protect_enabled = config["protect.enable"]
    module.observe_enabled = config["observe.enable"]
    module.profile_enabled = config["profile.enable"]
    module.shield_enabled = config["shield.enable"]


@fail_loudly("Failed to register detected framework")
def set_detected_framework(distribution_name: str):
    """
    Registers the detected framework by its distribution name.

    It is safe to call this method prior to initialization of agent state. In
    order to be effective, this method should be called prior to middleware
    initialization.
    """
    module.framework = Framework(distribution_name)


def detected_framework() -> Framework:
    return module.framework


@fail_loudly("Failed to register application name")
def set_application_name(name: str | None):
    """
    Registers the name of the application

    It is safe to call this method prior to initialization of agent state. In
    order to be effective, this method should be called prior to middleware
    initialization.
    """
    module.app_name = name


def set_sampling(config):
    update_sampler_config(config)


def set_exclusions(config: Mapping):
    module.exclusions = Exclusions(config)


def set_data_masking(config: Mapping):
    module.request_data_masker = RequestMasker(config)


def _log_and_warn_deprecated(msg):
    warnings.warn(msg, ContrastDeprecationWarning, stacklevel=2)
    logger.warning(msg)


def _check_middleware_warnings():
    # NOTE: currently, we are skipping framework-specific middleware deprecation
    # warnings. In the future, we might want to actually deprecate these. For now,
    # however, we are holding off.
    # this should be `if module.deprecated_middleware is not None:`
    if False:
        (  # pylint: disable=unpacking-non-sequence
            framework,
            is_asgi,
        ) = module.deprecated_middleware
        message = NO_SPECIFIC_MIDDLEWARE_WARNING.format(
            framework, "asgi" if is_asgi else "wsgi"
        )
        _log_and_warn_deprecated(message)

    # This configuration suppresses both warnings
    if not module.settings.config["agent.python.enable_automatic_middleware"]:
        return

    # Warn for the case where middleware is only explicitly configured,
    # missing sitecustomize early rewrites and patches.
    if not loader.SITECUSTOMIZE_LOADED:
        _log_and_warn_deprecated(MIDDLEWARE_WITHOUT_SITECUSTOMIZE_WARNING)
    # Warn for the case where middleware is explicitly configured but also detected automatically
    # An actual warning doesn't seem necessary in this case, just a log message
    elif not module.automatic_middleware.get():
        logger.warning(NO_EXPLICIT_MIDDLEWARE_WARNING)


@scope.contrast_scope()
def initialize():
    """
    If this method is called more than once per process, we use the is_initialized
    flag to only run the following work once:
        - library analysis thread initialization
        - turning on patches
        - hardcoded rule providers
        - scanning config rules
        - environment logging
        - loading common configuration
        - initializing settings

    In order to avoid a warning message, callers should check is_initialized()
    prior to calling this function.
    """
    with module.init_lock:
        if module.is_initialized:
            _check_middleware_warnings()
            logger.debug("WARNING: Attempted to initialize agent state more than once")
            return

        module.id = id(module)

        logger.info(
            "Initializing Contrast Agent %s",
            __name__,
            id=module.id,
            version=__version__,
        )

        if not initialize_settings():
            return

        if module.settings is None:
            logger.warning("Contrast Agent is not enabled.")
            return

        module.configured_server_name = _get_server_name(module.settings.config)
        module.configured_app_name = _get_app_name(
            module.settings.config, module.app_name
        )
        module.assess_tags = module.settings.config["assess.tags"]

        if not module.settings.is_agent_config_enabled():
            logger.warning("Contrast Agent is disabled by local configuration.")
            module.settings.log_effective_config()
            return

        # Must happen before any background thread starts, so that a gunicorn master
        # that initialized the agent waits for all of them before forking workers.
        gunicorn_patch.register_patches()

        add_config_watchers(module.settings.config)
        setup_security_logger(module.settings.config)
        module.settings.config.log_config()

        # NOTE (TODO: PYT-3016)
        # This assumes that initialize is only ever called from middleware.
        # If at some point this no longer holds, it may be necessary to pass a
        # flag to initialize indicating whether these warnings should be
        # processed or not.
        _check_middleware_warnings()

        # The rewriter is applied long before we have any settings or logger so
        # the deferred logs are finally processed here
        initialize_rewriter_scope(scope.contrast_scope, scope.pop_contrast_scope)
        initialize_rewriter_logger(logger)

        module.fireball_client = fireball.Client()
        if module.settings.config[
            "reporting.contrast.enable"
        ] and not initialize_application(module.fireball_client, module.settings):
            disable_agent(reason="Unable to initialize application in Contrast UI")
            module.settings.log_effective_config()
            return

        preinstrument = patch_controller.is_preinstrument_flag_set()
        shield_enabled = module.settings.config["shield.enable"] and (
            sys.version_info[:2] >= (3, 12)
        )

        if module.assess_enabled or preinstrument or shield_enabled:
            sys_monitoring.enable()

        # Eventually this should be handled by Fireball.

        module.fireball_client.new_effective_config(
            module.settings.generate_effective_config()
        )

        # This MUST happen after the initialization calls for TeamServer messaging
        # (sending server start and application start) to ensure that TeamServer will
        # accept the messages sent by our background reporting threads
        # Skip telemetry since it is enabled later in this method
        thread_watcher.ensure_running(module, skip_telemetry=True)

        module.settings.log_effective_config()

        # The LibraryReader discovers libraries once, then reports them
        # (inventory.analyze_libraries) and/or instruments CVE shields (shield.enable).
        analyze_libraries = bool(module.settings.is_analyze_libs_enabled())
        initialize_libraries(
            module.fireball_client,
            analyze_libraries=analyze_libraries,
            enable_shields=shield_enabled,
            preinstrument=preinstrument,
            shield_definitions_file=module.settings.config[
                "shield.test_definitions_file"
            ],
        )

        if module.settings.config["reporting.contrast.enable"]:
            module.fireball_client.new_server_inventory(
                ServerInventory(
                    operating_system=None,
                    runtime_path=None,
                    runtime_version=sys.version.split(" ")[0],
                    hostname=None,
                    is_kubernetes=None,
                    is_docker=None,
                    cloud_provider=None,
                    cloud_resource_id=None,
                    memory_metrics=None,
                )
            )

        registry_v2.register_policy_definitions(policy_v2.definitions())
        module.event_handlers = registry_v2.generate_policy_event_handlers(
            module.fireball_client,
            assess=module.assess_enabled,
            observe=module.observe_enabled,
            ai_usage=(
                module.observe_enabled
                and module.settings.config.get("observe.ai_usage.enable", False)
            ),
            protect=module.protect_enabled,
            shield=shield_enabled,
            shield_rate_limit_window_ms=module.settings.config[
                "shield.rate_limit_window_ms"
            ],
        )

        patch_controller.enable_patches(
            assess=module.assess_enabled,
            protect=module.protect_enabled,
            observe=module.observe_enabled,
            shield=shield_enabled,
            preinstrument=preinstrument,
        )

        if module.assess_enabled or preinstrument:
            # For now agent runtime starts before config scanning
            # this will be reset when time_limit_threshold is reached,
            # it doesn't symbolize the total agent runtime for all time.
            module.settings.agent_runtime_window = timer.now_ms()

            contrast_event.initialize(module.settings.config)

            run_providers_in_thread()
            # NOTE (TODO: PYT-3016) This should stay in middleware
            # scan_configs_in_thread()

        _log_environment(module.settings)

        if (module.protect_enabled or preinstrument) and not agent_lib.initialize(
            module.settings.config
        ):
            disable_agent(reason="Unable to initialize Protect analysis library")
            return

        if free_threading_enabled():
            disable_agent(
                reason=(
                    "Free-threading is enabled in this python process - Contrast cannot"
                    " run in this environment"
                )
            )
            return

        if jit_enabled():
            disable_agent(
                reason=(
                    "Python's experimental JIT compiler is enabled in this process -"
                    " Contrast cannot run in this environment"
                )
            )
            return

        logger.info(
            "Finished Initializing Contrast Agent %s",
            __name__,
            id=module.id,
        )

        if Telemetry is not None:
            contrast.TELEMETRY = Telemetry()
            contrast.TELEMETRY.start()
            atexit.register(contrast.TELEMETRY.stop)

        module.is_initialized = True


def disable_agent(reason: str):
    logger.error("Fatal error: Disabling Contrast", reason=reason)
    if module.settings and module.settings.config:
        enable_option = module.settings.config.get_option("enable")
        enable_option.override_value = False


def detected_deprecated_middleware(*, framework: str = "", is_asgi: bool = False):
    module.deprecated_middleware = (framework, is_asgi)


@contextmanager
def automatic_middleware():
    """
    Context manager to be used by automatic middleware hooks when initializing middleware

    This enables us to determine when middleware is initialized from within our
    automatic middleware hooks without having to change the API of any
    middleware classes.
    """
    try:
        module.automatic_middleware.set(True)
        yield
    finally:
        module.automatic_middleware.set(False)


def in_automatic_middleware() -> bool:
    return module.automatic_middleware.get()
