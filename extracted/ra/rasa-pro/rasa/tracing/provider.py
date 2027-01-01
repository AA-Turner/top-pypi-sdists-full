"""The process-owned OpenTelemetry SDK ``TracerProvider``.

Rasa owns exactly one SDK ``TracerProvider`` per process and installs it as
the OTel global. Every trace sink (OTLP/Jaeger backends, Langfuse, the
Inspector stream, Studio) only ever *adds* a span processor to it; nothing
else installs a global provider. OTel only lets the global be set once per
process, so a single owner keeps all sinks seeing the same spans regardless of
which one is configured first.

The provider is created on first use, which is the first sink or backend that
attaches, so a process that configures no tracing never installs an SDK
provider (third-party code calling ``trace.get_tracer`` keeps its no-op
tracers). When a Langfuse SDK client will be created at startup (a Langfuse
block, or Langfuse keys in a Mantle process's environment) it is created
eagerly, so the Langfuse SDK attaches to it instead of installing its own.

A foreign SDK provider that another library installed first is not adopted:
its span processors would receive Rasa's spans with prompts and tool payloads
before any per-sink content filter runs. Rasa then keeps its spans off and
says so once in the log. This happens when something calls
``trace.set_tracer_provider`` before Rasa configures tracing, for example:

- ``opentelemetry-instrument`` auto-instrumentation wrapping ``rasa run``,
  which installs an SDK provider at interpreter start;
- the ``OTEL_PYTHON_TRACER_PROVIDER`` environment variable, which makes the
  first ``trace.get_tracer_provider()`` call (Rasa's own included) install
  the named provider;
- a Langfuse SDK client, Sentry's OpenTelemetry integration or LiteLLM's
  OpenTelemetry callback initialised at import time by a custom action,
  plugin or other module imported before the CLI bootstrap;
- a test or embedding application that installed its own provider.

Each span processor attached to the owned provider can tell Rasa whether it
wants content attributes (:func:`register_content_preference`); content is
only built for spans when some processor wants it
(:func:`content_capture_wanted`).
"""

from __future__ import annotations

import os
import threading
import weakref
from typing import Callable, Dict, Optional, Sequence, Tuple

import structlog
from opentelemetry import trace
from opentelemetry.sdk.resources import SERVICE_NAME, Resource
from opentelemetry.sdk.trace import SpanProcessor, TracerProvider
from opentelemetry.sdk.trace.sampling import Sampler

from rasa.tracing.constants import (
    DEFAULT_TRACING_SERVICE_NAME,
    TRACING_SERVICE_NAME_ENV_VAR_NAME,
    resolve_tracing_service_name,
)

__all__ = [
    "DEFAULT_TRACING_SERVICE_NAME",
    "DEPLOYMENT_ENVIRONMENT_NAME_ATTRIBUTE",
    "RASA_ENVIRONMENT_ENV_VAR_NAME",
    "TRACING_SERVICE_NAME_ENV_VAR_NAME",
    "TracerCache",
    "content_capture_wanted",
    "get_tracer_provider",
    "has_span_processors",
    "register_content_preference",
    "span_processors",
    "tracing_enabled",
]

RASA_ENVIRONMENT_ENV_VAR_NAME = "RASA_ENVIRONMENT"
DEPLOYMENT_ENVIRONMENT_NAME_ATTRIBUTE = "deployment.environment.name"

structlogger = structlog.get_logger()

_provider_lock = threading.Lock()
_owned_provider: Optional[TracerProvider] = None

ContentPreference = Callable[[], bool]
"""Returns whether a span processor currently wants content attributes."""

_content_preferences: "weakref.WeakKeyDictionary[SpanProcessor, ContentPreference]" = (
    weakref.WeakKeyDictionary()
)


def get_tracer_provider(
    service_name: Optional[str] = None, *, sampler: Optional[Sampler] = None
) -> TracerProvider:
    """Return the process-owned SDK tracer provider, creating it on first use.

    On the first call a new provider is created and installed as the OTel
    global. Later calls return the same instance. A foreign SDK provider
    already installed globally is refused (see the module docstring): the
    returned provider then collects nothing, and :func:`tracing_enabled`
    stays ``False``.

    A newly created provider also carries ``deployment.environment.name``
    from the ``RASA_ENVIRONMENT`` environment variable when it is set, the
    same value tracker events carry as ``deployment_environment``.

    Args:
        service_name: ``service.name`` resource attribute for a newly created
            provider. Defaults to the ``TRACING_SERVICE_NAME`` environment
            variable, falling back to ``"rasa"``. The resource of an
            existing provider cannot change, so a differing name passed after
            creation is ignored with a warning.
        sampler: Sampler for a newly created provider; the SDK default
            (always on) when omitted. Ignored once the provider exists.

    Returns:
        The owned SDK ``TracerProvider``.
    """
    global _owned_provider

    with _provider_lock:
        if _owned_provider is None:
            _owned_provider = _create_provider(service_name, sampler)
        elif service_name is not None:
            _warn_on_service_name_mismatch(_owned_provider, service_name)
        return _owned_provider


def owned_tracer_provider() -> Optional[TracerProvider]:
    """Return the process-owned provider when one was created, else ``None``.

    Unlike :func:`get_tracer_provider` this never creates one, so callers that
    only need to adjust an existing sink leave processes without tracing
    untouched.
    """
    return _owned_provider


def tracing_enabled() -> bool:
    """Return whether spans created now reach at least one trace sink.

    The one gate shared by every span family (engine and voice): true only
    while the process-owned provider is the installed OTel global and has a
    span processor attached. Checked at call time, so a sink attached after
    startup applies to the next span.

    Returns:
        ``True`` when some sink listens for spans.
    """
    owned = _owned_provider
    if owned is None or trace.get_tracer_provider() is not owned:
        return False
    return has_span_processors(owned)


def has_span_processors(provider: trace.TracerProvider) -> bool:
    """Return whether spans created from *provider* reach at least one sink.

    An SDK provider without span processors still produces recording spans,
    so ``span.is_recording()`` alone cannot tell whether building expensive
    span attributes is worthwhile.

    Args:
        provider: Any OTel tracer provider (API proxy, no-op, or SDK).

    Returns:
        ``True`` only for an SDK provider with a registered span processor.
    """
    return bool(_span_processors(provider))


def span_processors(provider: trace.TracerProvider) -> Sequence[SpanProcessor]:
    """Return the span processors attached to *provider*.

    Args:
        provider: Any OTel tracer provider (API proxy, no-op, or SDK).

    Returns:
        The attached processors in order; empty unless *provider* is an SDK
        provider.
    """
    return _span_processors(provider)


def register_content_preference(
    processor: SpanProcessor, wants_content: ContentPreference
) -> None:
    """Record whether *processor* wants content attributes on the spans it gets.

    A Rasa sink that filters content on export registers itself here, so
    spans skip building content no attached sink would export. The
    preference is a callable and is asked at span time, so a sink whose
    setting changes at runtime reports its current choice. A processor that
    is never registered counts as wanting content (see
    :func:`content_capture_wanted`).

    Args:
        processor: A span processor attached, or about to be attached, to the
            owned provider.
        wants_content: Returns ``True`` while the processor exports content.
    """
    _content_preferences[processor] = wants_content


def content_capture_wanted() -> bool:
    """Return whether any span processor on the owned provider wants content.

    Content attributes (prompts, completions, tool payloads) are expensive to
    encode and only worth building when some processor may export them. Any
    processor without a registered preference counts as wanting content,
    since Rasa cannot tell what it does with them: e.g. a test's
    ``SimpleSpanProcessor``. The Langfuse SDK's processor registers the
    Langfuse content setting (:mod:`rasa.tracing.langfuse_config`).

    Returns:
        ``True`` when at least one attached processor wants content.
    """
    owned = _owned_provider
    if owned is None:
        return False
    for processor in _span_processors(owned):
        wants_content = _content_preferences.get(processor)
        if wants_content is None or wants_content():
            return True
    return False


class TracerCache:
    """Resolves one instrumentation scope's tracer once per global provider.

    The SDK builds a new ``Tracer`` and instrumentation scope per
    ``get_tracer`` call, so span helpers keep the tracer of the current
    global provider and resolve a new one only when the global changes.

    Args:
        instrumentation_name: Instrumentation scope name of the tracer.
    """

    def __init__(self, instrumentation_name: str) -> None:
        self.instrumentation_name = instrumentation_name
        self._cached: Tuple[Optional[trace.TracerProvider], Optional[trace.Tracer]] = (
            None,
            None,
        )

    def get(self) -> trace.Tracer:
        """Return the tracer of the current global provider.

        Returns:
            The tracer, resolved at call time so a provider installed late
            applies.
        """
        provider = trace.get_tracer_provider()
        cached_provider, cached_tracer = self._cached
        if cached_tracer is None or cached_provider is not provider:
            cached_tracer = provider.get_tracer(self.instrumentation_name)
            self._cached = (provider, cached_tracer)
        return cached_tracer


def _span_processors(provider: trace.TracerProvider) -> Sequence[SpanProcessor]:
    """Return the active span processors attached to an SDK *provider*.

    A processor that reports ``is_active`` false (the Inspector stream without
    subscribers) does not count as a sink: it neither enables tracing nor asks
    for content.
    """
    if not isinstance(provider, TracerProvider):
        return ()
    # The SDK exposes no public accessor for registered processors.
    active_processor = getattr(provider, "_active_span_processor", None)
    return tuple(
        processor
        for processor in getattr(active_processor, "_span_processors", ())
        if getattr(processor, "is_active", True)
    )


def _create_provider(
    service_name: Optional[str], sampler: Optional[Sampler]
) -> TracerProvider:
    """Create the owned provider and install it as the OTel global if possible."""
    provider = TracerProvider(
        resource=Resource.create(_resource_attributes(service_name)),
        **({"sampler": sampler} if sampler is not None else {}),
    )
    global_provider = trace.get_tracer_provider()
    if isinstance(global_provider, TracerProvider):
        _warn_foreign_global_refused(global_provider)
        return provider

    trace.set_tracer_provider(provider)
    if trace.get_tracer_provider() is not provider:
        _warn_global_provider_refused()
        return provider
    structlogger.debug(
        "tracing.provider.created",
        service_name=resolve_tracing_service_name(service_name),
        event_info="Created and installed the process-owned tracer provider.",
    )
    return provider


def _warn_foreign_global_refused(global_provider: TracerProvider) -> None:
    """Warn that another library's SDK provider holds the global slot.

    Happens when an SDK ``TracerProvider`` was installed before Rasa
    configured tracing: ``opentelemetry-instrument``,
    ``OTEL_PYTHON_TRACER_PROVIDER=sdk_tracer_provider``, a Langfuse SDK
    client, Sentry's OTel integration or LiteLLM's OTel callback set up at
    import time by a custom action or plugin, or a test that installed its
    own provider.

    Adopting it would hand Rasa's spans, prompts and tool payloads included,
    to that library's span processors before any per-sink content filter
    runs. Rasa's spans stay off instead.
    """
    structlogger.warning(
        "tracing.provider.foreign_global_refused",
        provider_type=type(global_provider).__name__,
        event_info=(
            "Another library already installed an OpenTelemetry SDK tracer "
            "provider as the global before Rasa configured tracing. Rasa does "
            "not attach to it, so Rasa's spans are not recorded and reach no "
            "configured trace sink. Configure Rasa's tracing before that "
            "library initialises, or remove its tracer provider."
        ),
    )


def _warn_global_provider_refused() -> None:
    """Warn that OTel kept a non-SDK global provider installed earlier.

    OTel lets the global be set once per process. This fires when code
    installed a provider that is not an SDK ``TracerProvider`` before Rasa
    did, for example an explicit ``trace.set_tracer_provider(
    NoOpTracerProvider())`` to silence tracing in an embedding application or
    test, or a vendor distribution with its own provider class (e.g. the
    Datadog ``ddtrace`` OTel provider). The owned provider still collects the
    spans Rasa creates through it, but the tracing gate reads the global and
    stays off, so no span reaches a sink.
    """
    structlogger.warning(
        "tracing.provider.global_not_installed",
        global_provider_type=type(trace.get_tracer_provider()).__name__,
        event_info=(
            "Another tracer provider was already installed as the OpenTelemetry "
            "global, so Rasa's tracer provider could not replace it. Spans will "
            "not reach any configured trace sink."
        ),
    )


def _resource_attributes(service_name: Optional[str]) -> Dict[str, str]:
    """Build the resource attributes of a newly created provider."""
    attributes = {SERVICE_NAME: resolve_tracing_service_name(service_name)}
    deployment_environment = os.environ.get(RASA_ENVIRONMENT_ENV_VAR_NAME)
    if deployment_environment:
        attributes[DEPLOYMENT_ENVIRONMENT_NAME_ATTRIBUTE] = deployment_environment
    return attributes


def _warn_on_service_name_mismatch(provider: TracerProvider, service_name: str) -> None:
    """Warn when a caller requests a service name the provider does not carry."""
    current_service_name = provider.resource.attributes.get(SERVICE_NAME)
    if current_service_name == service_name:
        return
    structlogger.warning(
        "tracing.provider.service_name_ignored",
        requested_service_name=service_name,
        service_name=current_service_name,
        event_info=(
            "The tracer provider already exists with a different service name; "
            "the requested service name is ignored."
        ),
    )
