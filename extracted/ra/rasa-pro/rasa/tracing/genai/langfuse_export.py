"""Langfuse as an OTLP/HTTP sink for engine spans.

Langfuse ingests OpenTelemetry traces natively
(https://langfuse.com/integrations/native/opentelemetry). The sink sends the
engine spans (instrumentation scope ``rasa.genai``) plus the voice call's root
span to ``<host>/api/public/otel/v1/traces`` with Basic auth and adds the
``langfuse.*`` attributes Langfuse needs to build its data model: session,
observation type, trace name, and observation input/output for ``chat`` spans.

The same module resolves the Langfuse project id once per process so the
``rasa.turn`` span can carry a link to its Langfuse trace for the Inspector.
"""

from __future__ import annotations

import base64
import re
import threading
import time
from typing import TYPE_CHECKING, Any, Callable, Dict, Mapping, Optional
from urllib.parse import quote, urlparse

import requests
import structlog
from opentelemetry.sdk.trace import ReadableSpan, TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from pydantic import BaseModel, ConfigDict, SecretStr

from rasa.shared.constants import SECRET_DATA_FORMAT_PATTERN
from rasa.shared.exceptions import RasaException
from rasa.shared.utils.io import resolve_environment_variables
from rasa.tracing.genai import semconv
from rasa.tracing.genai.export import (
    ContentFilteringSpanExporter,
    attach_otlp_http_sink,
    is_engine_sink_span,
    is_voice_call_span,
)
from rasa.tracing.voice.shared import semconv as voice_semconv

if TYPE_CHECKING:
    from rasa.mantle.config.tracing import LangfuseTracingSettings

structlogger = structlog.get_logger()

LANGFUSE_OTEL_TRACES_PATH = "/api/public/otel/v1/traces"
LANGFUSE_PROJECTS_PATH = "/api/public/projects"
# Without this header Langfuse can delay directly ingested OTel data by up to
# ten minutes.
LANGFUSE_INGESTION_VERSION_HEADER = "x-langfuse-ingestion-version"
LANGFUSE_INGESTION_VERSION = "4"
LANGFUSE_SINK_NAME = "langfuse"
LANGFUSE_PROJECT_LOOKUP_TIMEOUT_SECONDS = 10.0
# A failed project lookup is retried on the next link request once this much
# time has passed; the pause doubles per consecutive failure up to the maximum.
LANGFUSE_PROJECT_LOOKUP_RETRY_SECONDS = 30.0
LANGFUSE_PROJECT_LOOKUP_MAX_RETRY_SECONDS = 600.0

LANGFUSE_SESSION_ID = "langfuse.session.id"
LANGFUSE_TRACE_NAME = "langfuse.trace.name"
LANGFUSE_ENVIRONMENT = "langfuse.environment"
LANGFUSE_RELEASE = "langfuse.release"
LANGFUSE_OBSERVATION_TYPE = "langfuse.observation.type"
LANGFUSE_OBSERVATION_INPUT = "langfuse.observation.input"
LANGFUSE_OBSERVATION_OUTPUT = "langfuse.observation.output"
LANGFUSE_OBSERVATION_METADATA_PREFIX = "langfuse.observation.metadata."

OBSERVATION_TYPE_GENERATION = "generation"
OBSERVATION_TYPE_TOOL = "tool"
OBSERVATION_TYPE_SPAN = "span"

_OBSERVATION_TYPE_BY_OPERATION = {
    semconv.OPERATION_CHAT: OBSERVATION_TYPE_GENERATION,
    semconv.OPERATION_EXECUTE_TOOL: OBSERVATION_TYPE_TOOL,
}

# Langfuse maps ``gen_ai.tool.call.arguments`` / ``.result`` to observation
# input/output natively, but not ``gen_ai.input.messages`` /
# ``gen_ai.output.messages`` or the turn's text, so those are copied: chat
# content onto the generation, the turn's user text and agent messages onto
# the ``rasa.turn`` root, which Langfuse shows as the trace's input/output.
_OBSERVATION_CONTENT_COPIES = {
    semconv.GEN_AI_INPUT_MESSAGES: LANGFUSE_OBSERVATION_INPUT,
    semconv.GEN_AI_OUTPUT_MESSAGES: LANGFUSE_OBSERVATION_OUTPUT,
    semconv.RASA_TURN_INPUT: LANGFUSE_OBSERVATION_INPUT,
    semconv.RASA_TURN_OUTPUT: LANGFUSE_OBSERVATION_OUTPUT,
}

_OBSERVATION_METADATA_SOURCES = {
    semconv.RASA_LLM_PURPOSE: "purpose",
    semconv.RASA_LLM_ITERATION: "iteration",
}


class LangfuseSinkConfig(BaseModel):
    """Resolved connection settings of the Langfuse span sink.

    Attributes:
        host: Langfuse base URL (e.g. ``https://cloud.langfuse.com``).
        public_key: Resolved Langfuse public key.
        secret_key: Resolved Langfuse secret key.
        capture_content: Whether content attributes are exported.
        sample_rate: Fraction of traces exported, decided per trace id.
        environment: Langfuse environment stamped on every span, if any.
        release: Langfuse release stamped on every span, if any.
    """

    model_config = ConfigDict(frozen=True)

    host: str
    public_key: SecretStr
    secret_key: SecretStr
    capture_content: bool = True
    sample_rate: float = 1.0
    environment: Optional[str] = None
    release: Optional[str] = None

    @classmethod
    def from_settings(
        cls,
        settings: "LangfuseTracingSettings",
        *,
        environment_override: Optional[str] = None,
    ) -> "LangfuseSinkConfig":
        """Resolve ``integrations.yml`` Langfuse settings for the sink.

        Args:
            settings: The validated ``tracing:`` settings.
            environment_override: Environment name that replaces the
                configured ``environment`` (e.g. ``"e2e-test"``).

        Returns:
            The resolved sink configuration.

        Raises:
            RasaException: If a key is not written as ``${VAR}`` or references
                an unset environment variable, or the environment name is
                invalid (lowercase letters, digits, ``-`` and ``_``, at most
                40 characters, no ``langfuse`` prefix).
        """
        from rasa.tracing.langfuse_config import (
            _validate_environment_name,
            _validate_key_syntax,
        )

        extras = settings.model_extra or {}
        environment = environment_override or extras.get("environment")
        release = extras.get("release")
        _validate_key_syntax(settings.public_key, settings.private_key)
        _validate_environment_name(environment)
        return cls(
            host=settings.host,
            sample_rate=settings.sample_rate,
            public_key=SecretStr(_resolve_key("public_key", settings.public_key)),
            secret_key=SecretStr(_resolve_key("private_key", settings.private_key)),
            capture_content=settings.capture_content,
            environment=str(environment) if environment else None,
            release=str(release) if release else None,
        )

    @property
    def base_url(self) -> str:
        """The Langfuse base URL: the host without a trailing slash or traces path.

        A host configured as the full OTLP traces endpoint still yields the
        base URL the project lookup and the UI links need.
        """
        base = self.host.rstrip("/")
        if base.endswith(LANGFUSE_OTEL_TRACES_PATH):
            base = base[: -len(LANGFUSE_OTEL_TRACES_PATH)]
        return base


class LangfuseAttributeMapper:
    """Compute the ``langfuse.*`` attributes added to an exported span.

    Args:
        environment: Langfuse environment stamped on every span, if any.
        release: Langfuse release stamped on every span, if any.
    """

    def __init__(
        self, *, environment: Optional[str] = None, release: Optional[str] = None
    ) -> None:
        self._static_attributes: Dict[str, Any] = {}
        if environment:
            self._static_attributes[LANGFUSE_ENVIRONMENT] = environment
        if release:
            self._static_attributes[LANGFUSE_RELEASE] = release
        self._parent_is_voice_call: Callable[[ReadableSpan], bool] = lambda span: False

    def use_parents_of(self, exporter: ContentFilteringSpanExporter) -> None:
        """Tell voice turns apart by the voice call spans *exporter* saw start.

        A ``rasa.turn`` under a ``rasa.voice.call`` span belongs to the call's
        trace, which is named after the call; other turns name their trace.
        """
        self._parent_is_voice_call = exporter.parent_is_voice_call

    def __call__(
        self, span: ReadableSpan, attributes: Mapping[str, Any]
    ) -> Dict[str, Any]:
        """Return the Langfuse attributes for *span*.

        Args:
            span: The span being exported.
            attributes: The span's attributes after content filtering. Content
                copies are only made from content that survived the filter.

        Returns:
            Attributes to add to the exported span.
        """
        mapped = dict(self._static_attributes)
        conversation_id = attributes.get(semconv.RASA_CONVERSATION_ID)
        if conversation_id:
            mapped[LANGFUSE_SESSION_ID] = conversation_id
        mapped.update(
            _observation_type_attributes(
                span, attributes, self._parent_is_voice_call(span)
            )
        )
        for source, target in _OBSERVATION_CONTENT_COPIES.items():
            if source in attributes:
                mapped[target] = attributes[source]
        for source, key in _OBSERVATION_METADATA_SOURCES.items():
            if source in attributes:
                mapped[f"{LANGFUSE_OBSERVATION_METADATA_PREFIX}{key}"] = attributes[
                    source
                ]
        return mapped


class LangfuseTraceLinks:
    """Build Langfuse UI links once the project id is known.

    The project id is looked up from the Langfuse API in a background thread
    (:meth:`start_resolving`), started by the first link request, so no turn
    ever waits for it and processes that never serve a turn (e.g. CLI
    commands) never call the API. Until it is known, the link methods return
    ``None``. A failed lookup (Langfuse still starting, a DNS blip) is retried
    by a later link request after a pause that doubles per failure, so one
    transient failure does not leave the links off for the worker's lifetime.

    Args:
        config: The Langfuse sink configuration.
    """

    def __init__(self, config: LangfuseSinkConfig) -> None:
        self._config = config
        self._project_id: Optional[str] = None
        self._lock = threading.Lock()
        self._lookup_started = False
        self._failures = 0
        self._retry_at = 0.0

    @property
    def project_id(self) -> Optional[str]:
        """The Langfuse project id, once resolved."""
        return self._project_id

    def start_resolving(self) -> None:
        """Look up the project id in a daemon thread.

        A no-op while a lookup runs, once the id is known, and during the
        pause after a failed lookup.
        """
        with self._lock:
            if self._lookup_started or self._project_id is not None:
                return
            if time.monotonic() < self._retry_at:
                return
            self._lookup_started = True
        threading.Thread(
            target=self.resolve_project_id,
            name="langfuse-project-lookup",
            daemon=True,
        ).start()

    def resolve_project_id(self) -> Optional[str]:
        """Fetch and cache the project id; failures are logged, not raised.

        Returns:
            The project id, or ``None`` if the lookup failed (a later link
            request retries after the pause).
        """
        with self._lock:
            self._lookup_started = True
        try:
            if self._project_id is None:
                self._project_id = _fetch_project_id(self._config)
            return self._project_id
        finally:
            with self._lock:
                self._lookup_started = False
                if self._project_id is None:
                    self._schedule_retry()
                else:
                    self._failures = 0

    def _schedule_retry(self) -> None:
        pause = min(
            LANGFUSE_PROJECT_LOOKUP_RETRY_SECONDS * (2**self._failures),
            LANGFUSE_PROJECT_LOOKUP_MAX_RETRY_SECONDS,
        )
        self._failures += 1
        self._retry_at = time.monotonic() + pause

    def trace_url(self, trace_id: str) -> Optional[str]:
        """Return the Langfuse UI URL of a trace, if the project id is known."""
        if not self._project_id_known():
            return None
        return f"{self._project_url()}/traces/{trace_id}"

    def session_url(self, session_id: str) -> Optional[str]:
        """Return the Langfuse UI URL of a session, if the project id is known."""
        if not self._project_id_known():
            return None
        return f"{self._project_url()}/sessions/{quote(session_id, safe='')}"

    def _project_id_known(self) -> bool:
        """Whether the project id is known; starts its lookup when it is not."""
        if self._project_id is not None:
            return True
        self.start_resolving()
        return False

    def _project_url(self) -> str:
        return f"{self._config.base_url}/project/{self._project_id}"


_active_trace_links: Optional[LangfuseTraceLinks] = None


def active_langfuse_trace_links() -> Optional[LangfuseTraceLinks]:
    """Return the trace-link builder of the attached Langfuse sink, if any."""
    return _active_trace_links


def langfuse_basic_auth(config: LangfuseSinkConfig) -> str:
    """Return the ``Authorization`` header value for Langfuse's public API."""
    credentials = (
        f"{config.public_key.get_secret_value()}:"
        f"{config.secret_key.get_secret_value()}"
    )
    return f"Basic {base64.b64encode(credentials.encode()).decode()}"


def attach_langfuse_sink(
    provider: TracerProvider, config: LangfuseSinkConfig
) -> BatchSpanProcessor:
    """Attach the Langfuse sink to *provider* and prepare its trace links.

    OTLP/HTTP with Basic auth, restricted to the engine spans plus the voice
    call root span (:func:`~rasa.tracing.genai.export.is_engine_sink_span`),
    content forwarded according to ``config.capture_content``, ``langfuse.*``
    attributes added per span. Batching and delivery are those of
    :func:`~rasa.tracing.genai.export.attach_otlp_http_sink`.

    Args:
        provider: The process-owned tracer provider.
        config: The Langfuse sink configuration.

    Returns:
        The attached processor.
    """
    global _active_trace_links

    attribute_mapper = LangfuseAttributeMapper(
        environment=config.environment, release=config.release
    )
    processor = attach_otlp_http_sink(
        provider,
        endpoint=f"{config.base_url}{LANGFUSE_OTEL_TRACES_PATH}",
        headers={
            "Authorization": langfuse_basic_auth(config),
            LANGFUSE_INGESTION_VERSION_HEADER: LANGFUSE_INGESTION_VERSION,
        },
        keep_content=config.capture_content,
        span_filter=is_engine_sink_span,
        sample_rate=config.sample_rate,
        attribute_mapper=attribute_mapper,
        sink_name=LANGFUSE_SINK_NAME,
        log_host=urlparse(config.host).hostname,
    )
    if isinstance(processor.span_exporter, ContentFilteringSpanExporter):
        attribute_mapper.use_parents_of(processor.span_exporter)
    _active_trace_links = LangfuseTraceLinks(config)
    return processor


def _observation_type_attributes(
    span: ReadableSpan, attributes: Mapping[str, Any], parent_is_voice_call: bool
) -> Dict[str, Any]:
    if is_voice_call_span(span):
        return {
            LANGFUSE_OBSERVATION_TYPE: OBSERVATION_TYPE_SPAN,
            LANGFUSE_TRACE_NAME: voice_semconv.SPAN_NAME_VOICE_CALL,
        }
    if span.name == semconv.SPAN_NAME_TURN:
        turn_attributes = {LANGFUSE_OBSERVATION_TYPE: OBSERVATION_TYPE_SPAN}
        # A voice call is one trace named after its root span; its turns
        # must not rename it.
        if not parent_is_voice_call:
            turn_attributes[LANGFUSE_TRACE_NAME] = semconv.SPAN_NAME_TURN
        return turn_attributes
    operation = str(attributes.get(semconv.GEN_AI_OPERATION_NAME))
    observation_type = _OBSERVATION_TYPE_BY_OPERATION.get(operation)
    if observation_type is None:
        return {}
    mapped: Dict[str, Any] = {LANGFUSE_OBSERVATION_TYPE: observation_type}
    purpose = attributes.get(semconv.RASA_LLM_PURPOSE)
    # A root ``chat`` span (post-turn fact discovery, or any call made outside
    # a turn) is a trace of its own; without a name Langfuse lists it under
    # the span name ``chat <model>``.
    if operation == semconv.OPERATION_CHAT and span.parent is None and purpose:
        mapped[LANGFUSE_TRACE_NAME] = str(purpose)
    return mapped


def _resolve_key(name: str, value: str) -> str:
    resolved = str(resolve_environment_variables(value))
    if not resolved or re.match(SECRET_DATA_FORMAT_PATTERN, resolved):
        raise RasaException(
            f"The Langfuse '{name}' references an environment variable that is "
            f"not set."
        )
    return resolved


def _fetch_project_id(config: LangfuseSinkConfig) -> Optional[str]:
    try:
        response = requests.get(
            f"{config.base_url}{LANGFUSE_PROJECTS_PATH}",
            headers={"Authorization": langfuse_basic_auth(config)},
            timeout=LANGFUSE_PROJECT_LOOKUP_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        projects = response.json().get("data") or []
        project_id = projects[0].get("id") if projects else None
    except (requests.RequestException, ValueError, AttributeError) as error:
        structlogger.warning(
            "tracing.langfuse_sink.project_lookup_failed",
            error_type=type(error).__name__,
            event_info=(
                "Could not look up the Langfuse project id; the Inspector will "
                "not link turns to Langfuse traces."
            ),
        )
        return None
    if not project_id:
        structlogger.warning(
            "tracing.langfuse_sink.project_not_found",
            event_info="The Langfuse API returned no project for these keys.",
        )
        return None
    return str(project_id)
