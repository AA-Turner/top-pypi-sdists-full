"""Configure LiteLLM Langfuse tracing from ``endpoints.yml`` (CALM v1).

Loads Langfuse settings, validates ``${VAR}`` key references, sets
``LANGFUSE_*`` environment variables, and registers the LiteLLM Langfuse
callback. Mantle projects do not use this path: their engine spans reach
Langfuse through the OTLP span sink (:mod:`rasa.tracing.genai.langfuse_export`).
The validation helpers here are shared with ``integrations.yml`` validation.

For CALM projects (``endpoints.yml``), the Langfuse SDK client exports Rasa's
own spans through a span processor on the process-owned tracer provider. Their
content attributes (transcripts, prompts, tool payloads, exception text) are
stripped on the way to Langfuse unless the Langfuse entry sets
``capture_content: true`` (or, when the entry does not set it, the deprecated
``RASA_VOICE_CAPTURE_CONTENT`` environment variable is set), whatever other
sinks on the provider want.
LiteLLM's generation spans and any other non-Rasa spans reach Langfuse
unchanged.
"""

from __future__ import annotations

import os
import re
import weakref
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Text, Tuple, Union

import structlog
from opentelemetry import trace
from opentelemetry.sdk.trace import ReadableSpan, SpanProcessor

from rasa.shared.constants import SECRET_DATA_FORMAT_PATTERN
from rasa.shared.utils.io import resolve_environment_variables
from rasa.shared.utils.yaml import read_config_file
from rasa.tracing.constants import (
    ENDPOINTS_TRACING_CAPTURE_CONTENT_KEY,
    ENDPOINTS_TRACING_KEY,
    LANGFUSE_CONFIG_BASE_URL_KEY,
    LANGFUSE_CONFIG_DEBUG_KEY,
    LANGFUSE_CONFIG_ENVIRONMENT_KEY,
    LANGFUSE_CONFIG_MEDIA_UPLOAD_THREAD_COUNT_KEY,
    LANGFUSE_CONFIG_PRIVATE_KEY,
    LANGFUSE_CONFIG_PUBLIC_KEY,
    LANGFUSE_CONFIG_RELEASE_KEY,
    LANGFUSE_CONFIG_SAMPLE_RATE_KEY,
    LANGFUSE_CONFIG_TIMEOUT_KEY,
    LANGFUSE_ENV_VAR_DEBUG,
    LANGFUSE_ENV_VAR_HOST,
    LANGFUSE_ENV_VAR_MEDIA_UPLOAD_THREAD_COUNT,
    LANGFUSE_ENV_VAR_OTEL_HOST,
    LANGFUSE_ENV_VAR_PUBLIC_KEY,
    LANGFUSE_ENV_VAR_RELEASE,
    LANGFUSE_ENV_VAR_SAMPLE_RATE,
    LANGFUSE_ENV_VAR_SECRET_KEY,
    LANGFUSE_ENV_VAR_TIMEOUT,
    LANGFUSE_ENV_VAR_TRACING_ENVIRONMENT,
    LITELLM_ENV_VAR_USE_OTEL_REQUEST_SPAN,
    TRACING_TYPE_LANGFUSE,
)
from rasa.tracing.exceptions import (
    DuplicateTracingConfigException,
    InvalidLangfuseConfigException,
)
from rasa.tracing.genai.export import strip_content
from rasa.tracing.provider import register_content_preference, span_processors
from rasa.utils.endpoints import EndpointConfig

structlogger = structlog.get_logger()

# ``capture_content`` of the Langfuse entry last configured in this process.
_langfuse_capture_content = False

# Whether the Langfuse SDK client exports Rasa's own spans. Off for Mantle,
# whose Langfuse sink owns them.
_langfuse_exports_rasa_spans = True

# Langfuse SDK span processors that already strip content from Rasa's spans.
_filtered_langfuse_processors: "weakref.WeakSet[SpanProcessor]" = weakref.WeakSet()

_LANGFUSE_CONFIG_NOT_FOUND = "langfuse_configuration.langfuse_config_not_found"

# https://langfuse.com/docs/observability/features/environments#data-model
LANGFUSE_VALID_ENVIRONMENT_PATTERN = re.compile(r"^(?!langfuse)[a-z0-9-_]+$")

_LANGFUSE_CONFIG_VALUE_KEYS = (
    LANGFUSE_CONFIG_PUBLIC_KEY,
    LANGFUSE_CONFIG_PRIVATE_KEY,
    LANGFUSE_CONFIG_BASE_URL_KEY,
    LANGFUSE_CONFIG_TIMEOUT_KEY,
    LANGFUSE_CONFIG_DEBUG_KEY,
    LANGFUSE_CONFIG_ENVIRONMENT_KEY,
    LANGFUSE_CONFIG_RELEASE_KEY,
    LANGFUSE_CONFIG_MEDIA_UPLOAD_THREAD_COUNT_KEY,
    LANGFUSE_CONFIG_SAMPLE_RATE_KEY,
)


def configure_langfuse(
    endpoints_file: str, langfuse_environment_name: Optional[str] = None
) -> None:
    """Configure Langfuse callback for litellm from endpoints file.

    Args:
        endpoints_file: Path to endpoints configuration file.
        langfuse_environment_name: Optional environment name to force for Langfuse
            tracing (e.g. "E2E test", "DU test"). If provided, this overrides
            any environment configured in the endpoints file.
    """
    langfuse_config = _get_langfuse_config(endpoints_file)

    if not langfuse_config:
        structlogger.debug(
            _LANGFUSE_CONFIG_NOT_FOUND,
            event_info=(
                f"No Langfuse configuration found in {endpoints_file}, "
                f"Langfuse will not be configured."
            ),
        )
        return

    configure_langfuse_from_config(
        langfuse_config.kwargs,
        source=endpoints_file,
        langfuse_environment_name=langfuse_environment_name,
    )


def configure_langfuse_from_config(
    config: Mapping[str, Any],
    *,
    source: str,
    langfuse_environment_name: Optional[str] = None,
) -> None:
    """Configure Langfuse from an already-parsed config mapping.

    Validates keys, sets ``LANGFUSE_*`` environment variables, and registers the
    LiteLLM Langfuse callback.

    Args:
        config: Mapping with Langfuse keys (``public_key``, ``private_key``,
            ``host``, and optional knobs), typically ``EndpointConfig.kwargs``.
            ``capture_content: true`` lets the content of Rasa's own spans
            reach Langfuse; it is off by default.
        source: Human-readable origin used in log messages (e.g. file path).
        langfuse_environment_name: Optional environment name to force for
            Langfuse tracing (e.g. ``"e2e-test"``). Overrides any ``environment``
            value in *config* when provided.
    """
    if not _is_langfuse_available():
        return

    config_values = _config_values_from_mapping(config)
    _validate_langfuse_config(config_values)

    public_key = config_values[LANGFUSE_CONFIG_PUBLIC_KEY]
    private_key = config_values[LANGFUSE_CONFIG_PRIVATE_KEY]

    resolved_keys = _resolve_environment_variables(public_key, private_key)
    _set_langfuse_environment_variables(
        config_values,
        resolved_keys,
        langfuse_environment_name=langfuse_environment_name,
    )
    _create_langfuse_client(
        base_url=config_values[LANGFUSE_CONFIG_BASE_URL_KEY],
        capture_content_setting=config.get(ENDPOINTS_TRACING_CAPTURE_CONTENT_KEY),
    )
    _configure_litellm_callback()

    structlogger.info(
        "langfuse_configuration.langfuse_config_configured",
        event_info=f"Langfuse has been configured from {source}.",
    )


def configure_langfuse_for_project(
    endpoints_file: Optional[str] = None,
    *,
    project_root: str | Path | None = None,
    is_mantle: Optional[bool] = None,
    langfuse_environment_name: Optional[str] = None,
) -> None:
    """Configure the LiteLLM Langfuse callback for a non-Mantle project.

    Callers pass *is_mantle* when they have already resolved the engine
    (``configure_commandline`` does, from model metadata or layout). Otherwise
    the on-disk layout decides (see
    :func:`~rasa.shared.project_structure.has_mantle_project_layout`).

    A Mantle project exports its engine spans to Langfuse through the OTLP
    span sink (:func:`rasa.tracing.sinks.configure_trace_sinks`), so nothing
    is configured here: no ``LANGFUSE_*`` environment variables, no LiteLLM
    callback. ``LANGFUSE_*`` keys already in the environment would still let
    ``@observe`` create an SDK client lazily on the first message; it is
    created here instead, with Rasa's spans withheld from its processor so
    they reach Langfuse only through the sink. Every other project (CALM v1,
    including one with a stray ``integrations.yml`` but no second Mantle
    marker) reads Langfuse from ``endpoints.yml``.

    Without a Langfuse entry in ``endpoints.yml``, ``LANGFUSE_*`` environment
    variables alone still enable the Langfuse SDK. Its client is then created
    here too, so it keeps Rasa's spans like a configured one.

    Args:
        endpoints_file: Path to endpoints configuration, or ``None`` when the
            command has no ``--endpoints``. Ignored for Mantle contexts.
        project_root: Project directory used to detect the Mantle layout.
            Defaults to the current working directory.
        is_mantle: Whether the CLI context is Mantle, as resolved by the caller
            (see :func:`~rasa.shared.engine_version.is_mantle_cli_context`).
            ``None`` falls back to the on-disk project layout.
        langfuse_environment_name: Optional environment name override passed
            through to the apply path (e.g. ``"e2e-test"``).
    """
    from rasa.shared.project_structure import has_mantle_project_layout

    root = Path(project_root) if project_root is not None else Path.cwd()
    if is_mantle is None:
        is_mantle = has_mantle_project_layout(root)

    if is_mantle:
        structlogger.debug(
            "langfuse_configuration.mantle_uses_span_sink",
            event_info=(
                "Mantle project: Langfuse receives engine spans through the "
                "OTLP span sink, the LiteLLM Langfuse callback is not registered."
            ),
        )
        _create_langfuse_client(capture_content_setting=False, export_rasa_spans=False)
        return

    project_config = _endpoints_langfuse_config(endpoints_file)
    if project_config is None:
        _create_langfuse_client()
        return
    config, source = project_config
    configure_langfuse_from_config(
        config,
        source=source,
        langfuse_environment_name=langfuse_environment_name,
    )


def _endpoints_langfuse_config(
    endpoints_file: Optional[str],
) -> Optional[Tuple[Mapping[str, Any], str]]:
    """Return the Langfuse config of *endpoints_file* and its path, if any."""
    if not endpoints_file:
        structlogger.debug(
            _LANGFUSE_CONFIG_NOT_FOUND,
            event_info=(
                "No endpoints file was provided, Langfuse will not be configured."
            ),
        )
        return None

    endpoints_config = _get_langfuse_config(endpoints_file)
    if endpoints_config is None:
        structlogger.debug(
            _LANGFUSE_CONFIG_NOT_FOUND,
            event_info=(
                f"No Langfuse configuration found in {endpoints_file}, "
                "Langfuse will not be configured."
            ),
        )
        return None
    return endpoints_config.kwargs, str(endpoints_file)


def _is_langfuse_available() -> bool:
    """Check if Langfuse is available."""
    from rasa.builder.telemetry.langfuse_integration.langfuse_compat import (
        is_langfuse_available,
    )

    if not is_langfuse_available():
        structlogger.error(
            "langfuse_configuration.langfuse_not_available",
            event_info=(
                "Langfuse is not available. "
                "Please install langfuse via `pip install rasa-pro[monitoring]`. "
                "Langfuse will not be configured."
            ),
        )
        return False
    return True


def read_endpoints_langfuse_config(
    endpoints_file: Optional[str],
) -> Optional[EndpointConfig]:
    """Return the Langfuse ``tracing:`` entry of *endpoints_file*, if any.

    Args:
        endpoints_file: Path to ``endpoints.yml``; ``None`` or a missing file
            yields ``None``.
    """
    if not endpoints_file or not Path(endpoints_file).is_file():
        return None
    return _get_langfuse_config(endpoints_file)


def _get_langfuse_config(endpoints_file: str) -> Optional[EndpointConfig]:
    """Read Langfuse configuration from endpoints file."""
    if not endpoints_file:
        return None

    try:
        content = read_config_file(endpoints_file)
    except FileNotFoundError:
        structlogger.debug(
            "langfuse_configuration.endpoints_file_not_found",
            event_info=(
                f"Endpoints file not found: {endpoints_file}, "
                f"Langfuse will not be configured."
            ),
        )
        return None
    except Exception:
        structlogger.error(
            "langfuse_configuration.endpoints_file_read_error",
            event_info=(
                f"Error reading endpoints file: {endpoints_file}, "
                f"Langfuse will not be configured."
            ),
        )
        return None

    if content.get(ENDPOINTS_TRACING_KEY) is None:
        return None

    tracing_config: Union[List[Dict[Text, Any]], Dict[Text, Any]] = content.get(
        ENDPOINTS_TRACING_KEY, []
    )

    tracing_configs = _parse_tracing_configs(tracing_config)

    langfuse_configs = [
        config for config in tracing_configs if config.type == TRACING_TYPE_LANGFUSE
    ]

    if len(langfuse_configs) == 0:
        return None

    if len(langfuse_configs) > 1:
        _log_multiple_langfuse_configs_error(endpoints_file)
        raise DuplicateTracingConfigException(
            f"Multiple Langfuse configs found in {endpoints_file}, "
            "which is not supported. Only one Langfuse config is allowed."
        )

    return langfuse_configs[0]


def _parse_tracing_configs(
    tracing_config: Union[List[Dict[Text, Any]], Dict[Text, Any]],
) -> List[EndpointConfig]:
    """Parse tracing configuration into list of EndpointConfig objects."""
    if isinstance(tracing_config, list):
        return [EndpointConfig.from_dict(item) for item in tracing_config]
    else:
        return [EndpointConfig.from_dict(tracing_config)]


def _log_multiple_langfuse_configs_error(endpoints_file: str) -> None:
    """Log error when multiple Langfuse configs are found."""
    structlogger.error(
        "langfuse_configuration.multiple_langfuse_configs",
        event_info=(
            f"Multiple Langfuse configs found in {endpoints_file}, "
            f"which is not supported. Only one Langfuse config is allowed."
        ),
    )


def _extract_langfuse_config_values(
    langfuse_config: EndpointConfig,
) -> Dict[str, Any]:
    """Extract all configuration values from Langfuse EndpointConfig."""
    return _config_values_from_mapping(langfuse_config.kwargs)


def _config_values_from_mapping(config: Mapping[str, Any]) -> Dict[str, Any]:
    """Normalize a Langfuse config mapping to the apply-path value dict."""
    return {key: config.get(key) for key in _LANGFUSE_CONFIG_VALUE_KEYS}


def _resolve_environment_variables(
    public_key: str, private_key: str
) -> Dict[str, Union[str, List[Any], Dict[str, Any]]]:
    """Resolve environment variables in public and secret keys."""
    return {
        LANGFUSE_CONFIG_PUBLIC_KEY: resolve_environment_variables(public_key),
        LANGFUSE_CONFIG_PRIVATE_KEY: resolve_environment_variables(private_key),
    }


def _set_langfuse_environment_variables(
    config_values: Dict[str, Any],
    resolved_keys: Dict[str, Optional[str]],
    langfuse_environment_name: Optional[str] = None,
) -> None:
    """Set Langfuse environment variables for LiteLLM integration.

    Logs warnings when overwriting existing environment variables.
    """
    # Map of config keys to (source dict, environment variable name)
    env_var_mappings = [
        (LANGFUSE_CONFIG_PUBLIC_KEY, resolved_keys, LANGFUSE_ENV_VAR_PUBLIC_KEY),
        (LANGFUSE_CONFIG_PRIVATE_KEY, resolved_keys, LANGFUSE_ENV_VAR_SECRET_KEY),
        # The configured host feeds two independent Langfuse code paths, so it is
        # mapped to two env vars: LANGFUSE_OTEL_HOST for litellm's OTEL exporter,
        # and LANGFUSE_HOST for the standalone langfuse SDK client used in
        # langfuse_telemetry.py (which ignores LANGFUSE_OTEL_HOST and otherwise
        # falls back to the hardcoded https://cloud.langfuse.com). See ENG-3041.
        (LANGFUSE_CONFIG_BASE_URL_KEY, config_values, LANGFUSE_ENV_VAR_OTEL_HOST),
        (LANGFUSE_CONFIG_BASE_URL_KEY, config_values, LANGFUSE_ENV_VAR_HOST),
        (LANGFUSE_CONFIG_TIMEOUT_KEY, config_values, LANGFUSE_ENV_VAR_TIMEOUT),
        (LANGFUSE_CONFIG_DEBUG_KEY, config_values, LANGFUSE_ENV_VAR_DEBUG),
        (LANGFUSE_CONFIG_RELEASE_KEY, config_values, LANGFUSE_ENV_VAR_RELEASE),
        (
            LANGFUSE_CONFIG_MEDIA_UPLOAD_THREAD_COUNT_KEY,
            config_values,
            LANGFUSE_ENV_VAR_MEDIA_UPLOAD_THREAD_COUNT,
        ),
        (LANGFUSE_CONFIG_SAMPLE_RATE_KEY, config_values, LANGFUSE_ENV_VAR_SAMPLE_RATE),
    ]

    def _set_env_var(env_var_name: str, value: Optional[Any]) -> None:
        if value is None:
            return
        # Endpoints YAML parses bare scalars to native Python types (e.g.
        # `debug: true` -> bool, `timeout: 30` -> int, `sample_rate: 0.5` ->
        # float), but os.environ only accepts str. Coerce here so the documented
        # unquoted syntax works without a TypeError. Booleans are lowercased so
        # they match what Langfuse/LiteLLM expect (and the quoted "true"/"false"
        # workaround) rather than Python's capitalized str(True) == "True".
        string_value = str(value).lower() if isinstance(value, bool) else str(value)
        existing_value = os.getenv(env_var_name)
        # Only warn when the value is actually changing to reduce log noise
        if existing_value is not None and existing_value != string_value:
            structlogger.warning(
                "langfuse_configuration.overwriting_env_var",
                event_info=(
                    f"Overwriting existing environment variable '{env_var_name}' "
                    f"with value from Langfuse configuration."
                ),
                env_var_name=env_var_name,
            )
        os.environ[env_var_name] = string_value

    for config_key, source_dict, env_var_name in env_var_mappings:
        _set_env_var(env_var_name, source_dict.get(config_key))

    # Decide langfuse environment name value once, then set
    environment = (
        langfuse_environment_name
        if langfuse_environment_name is not None
        else config_values.get(LANGFUSE_CONFIG_ENVIRONMENT_KEY)
    )
    _set_env_var(LANGFUSE_ENV_VAR_TRACING_ENVIRONMENT, environment)


def _capture_content(capture_content_setting: Any) -> bool:
    """Return whether the Langfuse entry opts Rasa's span content in.

    The entry's ``capture_content`` decides when set; otherwise the deprecated
    ``RASA_VOICE_CAPTURE_CONTENT`` environment variable does, with the same
    parsing and deprecation warning as the OTLP and Jaeger entries
    (:func:`~rasa.tracing.backend_tracing_config.resolve_capture_content`).
    """
    from rasa.tracing.backend_tracing_config import resolve_capture_content

    return resolve_capture_content(
        capture_content_setting,
        source=f"{TRACING_TYPE_LANGFUSE}.{ENDPOINTS_TRACING_CAPTURE_CONTENT_KEY}",
    )


def _create_langfuse_client(
    base_url: Optional[str] = None,
    *,
    capture_content_setting: Any = None,
    export_rasa_spans: bool = True,
) -> None:
    """Create the Langfuse client, exporting Rasa's spans along with LLM spans.

    Langfuse SDK v4 exports only LLM spans unless told otherwise (see
    ``should_export_span``). The client reads its other settings from the
    ``LANGFUSE_*`` environment variables, so this runs after they are set; later
    ``get_client()`` calls return this instance. Does nothing unless Langfuse
    credentials are set. A failure is logged rather than raised, so a broken
    Langfuse setup never stops the assistant; Rasa's spans may then not reach
    Langfuse.

    The client's span processor then receives Rasa's spans without content
    unless content capture is on (see the module docstring).

    Args:
        base_url: The configured Langfuse host. Passed explicitly, it wins over
            a ``LANGFUSE_BASE_URL`` in the environment, which the SDK prefers to
            ``LANGFUSE_HOST``, so Rasa's spans go to the same host as LiteLLM's.
            ``None`` leaves the host to the environment.
        capture_content_setting: The Langfuse entry's ``capture_content``
            value, ``None`` when unset. When unset, the deprecated
            ``RASA_VOICE_CAPTURE_CONTENT`` environment variable decides.
            Resolved only when the client is created, so an unconfigured
            Langfuse logs no warning.
        export_rasa_spans: Whether the client's processor receives Rasa's
            own spans at all. ``False`` for Mantle, whose Langfuse sink
            exports them; the processor then gets only non-Rasa spans.
    """
    from rasa.builder.telemetry.langfuse_integration.langfuse_compat import (
        should_export_span,
        with_langfuse,
    )

    global _langfuse_capture_content, _langfuse_exports_rasa_spans

    with with_langfuse() as langfuse_module:
        if langfuse_module is None:
            return
        _langfuse_capture_content = _capture_content(capture_content_setting)
        _langfuse_exports_rasa_spans = export_rasa_spans
        processors_before = span_processors(trace.get_tracer_provider())
        try:
            langfuse_module.Langfuse(
                base_url=base_url, should_export_span=should_export_span
            )
        except Exception as e:
            structlogger.warning(
                "langfuse_configuration.client_creation_failed",
                error=repr(e),
            )
            return
        _filter_langfuse_content(processors_before)


def _filter_langfuse_content(processors_before: Sequence[SpanProcessor]) -> None:
    """Strip content from Rasa's spans in every Langfuse SDK span processor.

    The SDK attaches its processor to the global tracer provider while the
    client is created and exposes no handle to it, so the processor is found
    as the one the client added, or (when an earlier client with the same
    keys is reused) by its class living in the ``langfuse`` package.

    Args:
        processors_before: The global provider's processors before the client
            was created.
    """
    current = span_processors(trace.get_tracer_provider())
    langfuse_processors = [
        processor
        for processor in current
        if not any(processor is before for before in processors_before)
        or type(processor).__module__.split(".")[0] == "langfuse"
    ]
    for processor in langfuse_processors:
        if processor not in _filtered_langfuse_processors:
            _filter_langfuse_processor_content(processor)
    if not langfuse_processors:
        structlogger.debug(
            "langfuse_configuration.no_span_processor",
            event_info=(
                "The Langfuse client attached no span processor to Rasa's "
                "tracer provider, so Rasa's spans do not reach Langfuse."
            ),
        )


def _filter_langfuse_processor_content(processor: SpanProcessor) -> None:
    """Make *processor* receive Rasa's spans without content unless opted in.

    Every span processor on a provider shares the same span objects, so the
    processor's ``on_end`` is wrapped to hand it a copy without content
    (:func:`~rasa.tracing.genai.export.strip_content`); other processors still
    see the original span. Spans of other scopes (LiteLLM, the Langfuse SDK)
    pass unchanged. For Mantle (see ``export_rasa_spans`` of
    :func:`_create_langfuse_client`) Rasa's spans are withheld from the
    processor entirely. The processor's content preference is registered, so
    content is only built when some sink wants it. If the wrapper cannot be
    installed, the processor is shut down instead of exporting content.

    Args:
        processor: A Langfuse SDK span processor on the owned provider.
    """
    from rasa.builder.telemetry.langfuse_integration.langfuse_compat import (
        is_rasa_span,
    )

    deliver = processor.on_end

    def _on_end_without_content(span: ReadableSpan) -> None:
        if is_rasa_span(span):
            if not _langfuse_exports_rasa_spans:
                return
            if not _langfuse_wants_content():
                span = strip_content(span)
        deliver(span)

    try:
        processor.on_end = _on_end_without_content  # type: ignore[method-assign]
        _filtered_langfuse_processors.add(processor)
    except (AttributeError, TypeError) as error:
        structlogger.warning(
            "langfuse_configuration.content_filter_not_installed",
            processor_type=type(processor).__name__,
            error=repr(error),
            event_info=(
                "Could not strip content from Rasa's spans before they reach "
                "Langfuse, so the Langfuse span processor is shut down and "
                "no spans are sent to Langfuse from this process."
            ),
        )
        processor.shutdown()
        return
    register_content_preference(processor, _langfuse_wants_content)


def _langfuse_wants_content() -> bool:
    """Return whether Rasa's spans currently keep their content in Langfuse."""
    return _langfuse_exports_rasa_spans and _langfuse_capture_content


def _configure_litellm_callback() -> None:
    """Configure LiteLLM to use Langfuse as a callback."""
    import litellm

    from rasa.tracing.rasa_langfuse_otel_logger import build_rasa_langfuse_otel_logger

    # LiteLLM will automatically trace LLM calls to langfuse if these environment
    # variables are set and the callback is configured. We pass a Rasa-owned
    # LangfuseOtelLogger subclass so assistant text is not dropped when tool
    # calls are present (see rasa.tracing.rasa_langfuse_otel_logger).
    #
    # Async completions use ``litellm._async_success_callback``; string callbacks
    # are duplicated there by LiteLLM during ``function_setup``, but a concrete
    # logger instance must be registered on both lists explicitly.
    _logger = build_rasa_langfuse_otel_logger()
    litellm.success_callback = [_logger]
    litellm._async_success_callback = [_logger]

    # Force LiteLLM to emit its own populated LLM request span. As of litellm
    # 1.87.0 it skips that span whenever a parent OTEL span is active and stamps
    # attributes onto the parent instead. Rasa's command generator always runs
    # inside an ``@observe(capture_input=False, capture_output=False)`` parent,
    # so without this the Input/Output are dropped (ENG-2929). Set on the process
    # environment so it overrides an inherited value (there is no legitimate
    # reason to run Langfuse tracing with this disabled).
    os.environ[LITELLM_ENV_VAR_USE_OTEL_REQUEST_SPAN] = "true"
    structlogger.debug(
        "langfuse_configuration.forcing_litellm_request_span",
        event_info=(
            f"Set '{LITELLM_ENV_VAR_USE_OTEL_REQUEST_SPAN}=true' so LiteLLM emits "
            f"a populated LLM request span under Rasa's tracing spans."
        ),
    )


def validate_langfuse_config_mapping(config: Mapping[str, Any]) -> None:
    """Validate a Langfuse config mapping.

    Checks required keys, ``${VAR}`` syntax for public/private keys, and the
    optional environment name. Shared by the apply path and train-time
    ``integrations.yml`` validation.

    Args:
        config: Mapping with Langfuse keys (``public_key``, ``private_key``,
            ``host``, and optional knobs).

    Raises:
        InvalidLangfuseConfigException: If the mapping fails validation.
    """
    _validate_langfuse_config(_config_values_from_mapping(config))


def _validate_langfuse_config(config_values: Dict[str, Any]) -> None:
    """Validate Langfuse configuration."""
    _validate_required_keys(
        config_values,
        [
            LANGFUSE_CONFIG_PUBLIC_KEY,
            LANGFUSE_CONFIG_PRIVATE_KEY,
            LANGFUSE_CONFIG_BASE_URL_KEY,
        ],
    )

    public_key = config_values[LANGFUSE_CONFIG_PUBLIC_KEY]
    private_key = config_values[LANGFUSE_CONFIG_PRIVATE_KEY]
    _validate_key_syntax(public_key, private_key)
    _validate_environment_name(config_values.get(LANGFUSE_CONFIG_ENVIRONMENT_KEY))


def _validate_environment_name(environment: Optional[str]) -> None:
    """Validate the optional Langfuse environment name if provided.

    The environment must match the regex ^(?!langfuse)[a-z0-9-_]+$ and be at most
    40 characters long.
    """
    if not environment:
        return

    if (
        not isinstance(environment, str)
        or len(environment) > 40
        or not LANGFUSE_VALID_ENVIRONMENT_PATTERN.match(environment)
    ):
        error_message = (
            f"Invalid Langfuse environment: '{environment}'. It can only contain "
            f"lowercase letters, numbers, hyphens, and underscores. It cannot start "
            f"with 'langfuse' prefix and must be at most 40 characters long."
        )
        structlogger.error(
            "langfuse_configuration.invalid_environment",
            event_info=error_message,
            environment=environment,
        )
        raise InvalidLangfuseConfigException(error_message)


def _validate_required_keys(
    config_values: Dict[str, Any], required_keys: List[str]
) -> None:
    """Validate that required keys are provided."""
    missing_keys: List[str] = []
    for key in required_keys:
        if not config_values[key]:
            missing_keys.append(key)

    if missing_keys:
        structlogger.error(
            "tracing.langfuse_config.invalid_config",
            event_info=(
                f"Langfuse config is invalid. The following keys are required and "
                f"currently not configured: {missing_keys}."
            ),
        )
        raise InvalidLangfuseConfigException(
            f"Langfuse config is invalid. The following keys are required and "
            f"currently not configured: {missing_keys}."
        )


def _validate_key_syntax(public_key: str, secret_key: str) -> None:
    """Validate that keys use the correct ${VAR} syntax for environment variables."""
    if not re.match(SECRET_DATA_FORMAT_PATTERN, public_key) or not re.match(
        SECRET_DATA_FORMAT_PATTERN, secret_key
    ):
        structlogger.error(
            "langfuse_configuration.langfuse_config_invalid",
            event_info=(
                f"Langfuse config is invalid: {LANGFUSE_CONFIG_PUBLIC_KEY} and "
                f"{LANGFUSE_CONFIG_PRIVATE_KEY} need to be provided via the "
                f"${{syntax}}."
            ),
        )
        raise InvalidLangfuseConfigException(
            f"Langfuse config is invalid: {LANGFUSE_CONFIG_PUBLIC_KEY} and "
            f"{LANGFUSE_CONFIG_PRIVATE_KEY} need to be provided via the ${{syntax}}."
        )
