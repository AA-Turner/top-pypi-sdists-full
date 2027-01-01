"""Attach configured trace sinks to the process-owned tracer provider.

:func:`configure_trace_sinks` is called by
:func:`rasa.tracing.process_observability.configure_process_observability`,
the one observability bootstrap of every process that serves conversations:
the CLI process (from ``rasa.hooks.configure_commandline``) and each Sanic
spawn worker (from ``rasa.core.run``), which does not inherit the parent's
span processors. It runs before the tracing backends, metrics and Langfuse
are configured so a provider it creates is the one they attach to.

The provider itself is created lazily by whichever sink or backend attaches
first (:func:`rasa.tracing.provider.get_tracer_provider`). The exceptions are
the cases where a Langfuse SDK client is created at startup: the SDK installs
its own global provider unless an SDK provider already exists, and Rasa
refuses that one. So the owned provider is created here first for a
configured Langfuse block (named after the ``tracing:`` block and, for CALM,
sampling traces at the block's ``sample_rate``) and for a Mantle project with
Langfuse keys in the environment but no Langfuse block.

That ``sample_rate`` is process-wide: the Langfuse SDK attaches its own span
processor to the owned provider, which Rasa cannot sample per sink, so the
rate is applied by the provider's sampler and every other backend on the
provider (OTLP, Jaeger) receives the same sampled subset of traces.

The Studio sink publishes through the event broker of the agent serving
conversations, so :func:`attach_studio_broker_sink` is called (through
:func:`rasa.core.agent.attach_studio_span_sink`) where the server installs an
agent instead: at startup, and on ``PUT /model``; spawn workers install their
own agent and attach it there.

Backends from the ``tracing:`` block (``integrations.yml`` for Mantle
projects, ``endpoints.yml`` otherwise) keep their own wiring in
:mod:`rasa.tracing.backend_tracing_config`; this module reads that block's
``service_name`` so a worker's provider resource matches the parent's.
"""

from __future__ import annotations

import asyncio
import threading
import weakref
from pathlib import Path
from typing import TYPE_CHECKING, Any, Mapping, Optional, Tuple

import structlog
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.sdk.trace.sampling import (
    ParentBased,
    Sampler,
    TraceIdRatioBased,
)

from rasa.shared.exceptions import RasaException
from rasa.tracing.constants import (
    ENDPOINTS_TRACING_KEY,
    ENDPOINTS_TRACING_SERVICE_NAME_KEY,
    LANGFUSE_CONFIG_SAMPLE_RATE_KEY,
)
from rasa.tracing.provider import get_tracer_provider

if TYPE_CHECKING:
    from rasa.api.brokers.v1.base import EventBroker
    from rasa.mantle.config.tracing import LangfuseTracingSettings
    from rasa.tracing.genai.export import ContentFilteringSpanExporter

structlogger = structlog.get_logger()

_sinks_lock = threading.Lock()
# Providers the Langfuse sink is attached to, so a repeated configure call
# does not attach a second exporter.
_langfuse_sinks: "weakref.WeakSet[TracerProvider]" = weakref.WeakSet()
# The Studio sink's processor per provider, so a later agent load can point
# its exporter at its own broker (the previous agent's broker is closed on
# model reload) and shutdown can flush it before the broker closes.
_studio_sinks: weakref.WeakKeyDictionary[TracerProvider, BatchSpanProcessor] = (
    weakref.WeakKeyDictionary()
)
_studio_attach_locks: weakref.WeakKeyDictionary[
    TracerProvider, Tuple[asyncio.AbstractEventLoop, asyncio.Lock]
] = weakref.WeakKeyDictionary()


def configure_trace_sinks(
    endpoints_file: Optional[str],
    project_root: Optional[Path],
    *,
    is_mantle: Optional[bool] = None,
    langfuse_environment_name: Optional[str] = None,
) -> Optional[TracerProvider]:
    """Attach the configured trace sinks for this process.

    Called by ``configure_process_observability`` before the tracing
    backends, metrics and Langfuse are configured. Safe to call more than
    once in one process: each sink is attached at most once per provider.
    Invalid sink configuration is logged and skipped; it never aborts
    startup.

    A Mantle project attaches the Langfuse sink from ``tracing:`` in
    ``integrations.yml`` (``endpoints.yml`` is never consulted for it).
    Without that block but with Langfuse keys in the environment, the owned
    provider is created now so the Langfuse SDK client built at startup
    attaches to it instead of installing its own. A
    CALM project gets no sink here: its Langfuse keeps the LiteLLM callback
    (:mod:`rasa.tracing.langfuse_config`), and the owned provider is created
    now so the SDK attaches to it, sampled at the block's ``sample_rate``. The
    Studio sink is attached with the event broker, see
    :func:`attach_studio_broker_sink`.

    A Langfuse ``sample_rate`` becomes the sampler of the whole provider, so it
    also samples the OTLP or Jaeger backend configured next to Langfuse; a
    value that is not a number in ``[0, 1]`` is logged and ignored (every
    trace is kept).

    Args:
        endpoints_file: Path to ``endpoints.yml``, if any. For a non-Mantle
            project its ``tracing:`` block names a newly created provider; a
            Mantle project reads ``integrations.yml`` instead.
        project_root: Project directory. Defaults to the working directory.
        is_mantle: Whether this is a Mantle project, as resolved by the caller
            (see :func:`~rasa.shared.engine_version.is_mantle_cli_context`).
            ``None`` falls back to the on-disk project layout.
        langfuse_environment_name: Langfuse environment that overrides the
            configured one (e.g. ``"e2e-test"``).

    Returns:
        The process-owned tracer provider when one exists after this call,
        else ``None``.
    """
    from rasa.shared.project_structure import has_mantle_project_layout

    root = project_root if project_root is not None else Path.cwd()
    if is_mantle is None:
        is_mantle = has_mantle_project_layout(root)
    service_name = _configured_service_name(endpoints_file, root, is_mantle)
    if is_mantle:
        settings = _load_langfuse_settings(root)
        if settings is None:
            return _ensure_provider_for_ambient_langfuse_sdk(service_name)
        provider = get_tracer_provider(service_name=service_name)
        _ensure_langfuse_sink(provider, settings, langfuse_environment_name)
        return provider
    return _ensure_provider_for_langfuse_sdk(endpoints_file, service_name)


def _ensure_provider_for_langfuse_sdk(
    endpoints_file: Optional[str], service_name: Optional[str]
) -> Optional[TracerProvider]:
    """Create the owned provider now when the CALM Langfuse SDK is about to run.

    The SDK attaches to an installed SDK provider but would otherwise install
    its own, which Rasa does not adopt. The SDK applies its ``sample_rate``
    only to a provider it creates itself, so the rate is kept by sampling the
    owned provider. That sampler is process-wide: it applies to every sink and
    backend attached to the provider, not only to Langfuse. A Mantle project
    never reaches this path: its Langfuse sink samples itself
    (:mod:`rasa.tracing.genai.langfuse_export`), and its keys-only case is
    :func:`_ensure_provider_for_ambient_langfuse_sdk`.
    """
    langfuse_config = _endpoints_langfuse_config(endpoints_file)
    if langfuse_config is None:
        return None
    return get_tracer_provider(
        service_name=service_name,
        sampler=_sampler_for_rate(langfuse_config.get(LANGFUSE_CONFIG_SAMPLE_RATE_KEY)),
    )


def _ensure_provider_for_ambient_langfuse_sdk(
    service_name: Optional[str],
) -> Optional[TracerProvider]:
    """Create the owned provider now when Langfuse keys alone enable the SDK.

    For a Mantle project without a Langfuse block, ``LANGFUSE_PUBLIC_KEY`` and
    ``LANGFUSE_SECRET_KEY`` in the environment still make
    :func:`rasa.tracing.langfuse_config.configure_langfuse_for_project` create
    a Langfuse SDK client. With no SDK provider installed, the SDK installs its
    own as the global, Rasa refuses it and keeps its spans off, and the
    Inspector, which reads skill state from those spans, stays empty.

    Created now, the owned provider is the global the SDK attaches to. Its
    span processor is still given no Rasa spans. No sampler is set, so a
    ``LANGFUSE_SAMPLE_RATE`` in the environment, which the SDK applies only to
    a provider it creates itself, has no effect here.
    """
    from rasa.builder.telemetry.langfuse_integration.langfuse_compat import (
        is_langfuse_available,
        is_langfuse_configured,
    )

    if not (is_langfuse_available() and is_langfuse_configured()):
        return None
    return get_tracer_provider(service_name=service_name)


def _sampler_for_rate(sample_rate: object) -> Optional[Sampler]:
    """Return the provider sampler for a Langfuse ``sample_rate``.

    Returns ``None`` (the SDK's always-on default) when the rate is unset or
    ``1``, and also when it is not a number in ``[0, 1]``, which is logged:
    an invalid rate keeps every trace rather than silently dropping some.
    """
    if sample_rate is None:
        return None
    rate = _parse_sample_rate(sample_rate)
    if rate is None:
        structlogger.warning(
            "tracing.sinks.invalid_sample_rate",
            key=LANGFUSE_CONFIG_SAMPLE_RATE_KEY,
            value=repr(sample_rate),
            event_info=(
                f"Langfuse '{LANGFUSE_CONFIG_SAMPLE_RATE_KEY}' must be a number "
                f"between 0 and 1, got {sample_rate!r}. Every trace is kept."
            ),
        )
        return None
    if rate >= 1.0:
        return None
    # Trace-id ratio, parent based: the decision is made once per trace from
    # its trace id at the root span, and child spans follow their parent's
    # decision, so a trace is kept or dropped whole. See
    # https://opentelemetry-python.readthedocs.io/en/latest/sdk/trace.sampling.html
    return ParentBased(TraceIdRatioBased(rate))


def _parse_sample_rate(sample_rate: object) -> Optional[float]:
    """Return *sample_rate* as a float in ``[0, 1]``, or ``None`` if it is not one."""
    if isinstance(sample_rate, bool):
        return None
    try:
        rate = float(sample_rate)  # type: ignore[arg-type,unused-ignore]
    except (TypeError, ValueError):
        return None
    if not 0.0 <= rate <= 1.0:
        return None
    return rate


def _endpoints_langfuse_config(
    endpoints_file: Optional[str],
) -> Optional[Mapping[str, Any]]:
    """Return the Langfuse ``tracing:`` entry of ``endpoints.yml``, if any."""
    from rasa.tracing.langfuse_config import read_endpoints_langfuse_config

    langfuse_config = read_endpoints_langfuse_config(endpoints_file)
    return langfuse_config.kwargs if langfuse_config is not None else None


def _configured_service_name(
    endpoints_file: Optional[str], project_root: Path, is_mantle: bool
) -> Optional[str]:
    """Return the backend tracer's ``service_name``, if the project sets one.

    Mantle projects declare it under ``tracing:`` in ``integrations.yml``, the
    only tracing source :mod:`rasa.tracing.backend_tracing_config` reads for
    them; other projects under ``tracing:`` in ``endpoints.yml``. An invalid
    ``integrations.yml`` block is left to the backend tracer to report.
    """
    if is_mantle:
        return _integrations_service_name(project_root)
    return _endpoints_service_name(endpoints_file)


def _integrations_service_name(project_root: Path) -> Optional[str]:
    """Return ``service_name`` of the OTLP or Jaeger entry in ``integrations.yml``."""
    # Lazy import so CALM-only runs do not pull Mantle config modules.
    from rasa.mantle.config.tracing import load_integration_tracing

    try:
        settings = load_integration_tracing(project_root, tracer="backend")
    except RasaException as error:
        structlogger.debug(
            "tracing.sinks.integration_tracing_invalid",
            event_info=f"Could not read 'tracing:' from integrations.yml: {error}",
        )
        return None
    if settings is None or settings.backend is None:
        return None
    return settings.backend.service_name


async def attach_studio_broker_sink(
    provider: TracerProvider,
    broker: Optional["EventBroker"],
    is_mantle_project: bool,
) -> None:
    """Publish the engine spans of a Mantle project to Studio through *broker*.

    Studio telemetry rides the transport of the conversation events, today the
    event broker. The sink is attached when the project is a Mantle project,
    *broker* supports telemetry
    (:meth:`~rasa.api.brokers.v1.EventBroker.supports_telemetry`; for
    Kafka, ``export_spans`` on the ``event_broker`` block) and the broker's
    span destination exists (for Kafka, the spans topic; checked once per
    broker, off the event loop). Content follows
    :meth:`~rasa.api.brokers.v1.EventBroker.captures_span_content`
    (Kafka: ``capture_content``, and never when ``stream_pii`` is off), so
    spans never carry PII the events would not.

    Attached at most once per provider. A later call with a broker (an agent
    reloaded with a new model) points the attached sink at the new broker
    after checking that broker's span destination, or detaches it when the
    new broker does not export spans or its destination is missing, so spans
    never go to a closed broker. Calls for one provider are serialized, so
    concurrent installs (startup and a ``/model`` reload) end with the last
    call's broker installed. A call without a broker (an agent loaded without
    endpoints) leaves the running agent's sink alone.

    Args:
        provider: The process-owned tracer provider.
        broker: The event broker of the agent now serving conversations;
            ``None`` when it has none.
        is_mantle_project: Whether that agent is a Mantle project, as
            resolved once by :func:`rasa.core.agent.load_agent` (see
            :func:`~rasa.shared.engine_version.is_mantle_cli_context`).
    """
    if broker is None:
        return
    async with _studio_attach_lock(provider):
        await _attach_or_retarget_studio_sink(provider, broker, is_mantle_project)


async def _attach_or_retarget_studio_sink(
    provider: TracerProvider, broker: "EventBroker", is_mantle_project: bool
) -> None:
    """Attach the Studio sink to *provider*, or point the attached one at *broker*.

    Whether a sink is attached is read from :data:`_studio_sinks` only.
    Callers hold the provider's attach lock, so concurrent agent loads apply
    in order and the last one's broker is the one installed.
    """
    if not exports_spans_to_studio(broker, is_mantle_project):
        _log_studio_export_skipped(broker, is_mantle_project)
        _detach_studio_sink(provider)
        return
    keep_content = _studio_keep_content(broker)
    exporter = _current_studio_exporter(provider)
    if exporter is not None and _exporter_broker(exporter) is broker:
        _retarget_studio_exporter(exporter, broker, keep_content)
        return
    # The check may wait on Kafka (up to its metadata timeout); keep the
    # event loop free while it does.
    if not await asyncio.to_thread(broker.telemetry_destination_exists):
        _log_studio_destination_missing(broker)
        _detach_studio_sink(provider)
        return

    from rasa.tracing.genai.broker_export import attach_broker_span_sink

    with _sinks_lock:
        processor = _studio_sinks.get(provider)
        if processor is None:
            _studio_sinks[provider] = attach_broker_span_sink(
                provider, broker, keep_content=keep_content
            )
            return
    exporter = _studio_exporter(processor)
    if exporter is not None:
        _retarget_studio_exporter(exporter, broker, keep_content)


def _detach_studio_sink(provider: TracerProvider) -> None:
    """Stop the attached Studio sink, if any, from publishing spans."""
    exporter = _current_studio_exporter(provider)
    if exporter is not None:
        _retarget_studio_exporter(exporter, None, keep_content=False)


def _studio_attach_lock(provider: TracerProvider) -> asyncio.Lock:
    """Return the lock serializing Studio sink attaches for *provider*.

    An ``asyncio.Lock`` belongs to one event loop, so a call from a different
    running loop (a later test, a re-created server loop) gets a fresh lock.
    """
    loop = asyncio.get_running_loop()
    with _sinks_lock:
        entry = _studio_attach_locks.get(provider)
        if entry is None or entry[0] is not loop:
            entry = (loop, asyncio.Lock())
            _studio_attach_locks[provider] = entry
        return entry[1]


def _current_studio_exporter(
    provider: TracerProvider,
) -> Optional["ContentFilteringSpanExporter"]:
    with _sinks_lock:
        processor = _studio_sinks.get(provider)
    return _studio_exporter(processor)


def _exporter_broker(
    exporter: "ContentFilteringSpanExporter",
) -> Optional["EventBroker"]:
    from rasa.tracing.genai.broker_export import BrokerSpanExporter

    inner = exporter.inner
    return inner.broker if isinstance(inner, BrokerSpanExporter) else None


def _log_studio_destination_missing(broker: "EventBroker") -> None:
    structlogger.warning(
        "tracing.studio_sink.destination_missing",
        broker=type(broker).__name__,
        event_info=(
            "The event broker's span destination does not exist (for "
            "Kafka, the spans topic), so spans are not exported to "
            "Studio. Create it, or enable topic auto-creation, and "
            "restart."
        ),
    )


async def shutdown_studio_sink(
    broker: "EventBroker", timeout_millis: int = 5000
) -> None:
    """Hand the spans queued for Studio to *broker*, then detach the Studio sink.

    Called before *broker* closes on server shutdown: the batch processor
    exports what it still queues and the broker flushes its spans within
    *timeout_millis*. The sink is then detached from *broker*, so a span that
    ends later (the final ``force_flush`` of the tracer provider) is not
    handed to a broker that no longer delivers it. The sink stays registered
    on the provider; a later agent load points it at its own broker. Runs the
    flush off the event loop. A no-op without a Studio sink, or when the sink
    publishes through another broker.

    Args:
        broker: The event broker about to be closed.
        timeout_millis: Upper bound for each flush step.
    """
    from rasa.tracing.provider import owned_tracer_provider

    provider = owned_tracer_provider()
    if provider is None:
        return
    with _sinks_lock:
        processor = _studio_sinks.get(provider)
    exporter = _studio_exporter(processor)
    if (
        processor is None
        or exporter is None
        or _exporter_broker(exporter) is not broker
    ):
        return

    def flush() -> None:
        # The processor hands its queue to the exporter; the exporter's own
        # flush then waits for the broker to deliver what it was handed.
        processor.force_flush(timeout_millis)
        exporter.force_flush(timeout_millis)

    try:
        await asyncio.to_thread(flush)
    except Exception as error:
        structlogger.warning("tracing.studio_sink.flush_failed", error=str(error))
    # A load that ran during the flush may already point the sink elsewhere.
    if _exporter_broker(exporter) is broker:
        _retarget_studio_exporter(exporter, None, keep_content=False)


def _studio_exporter(
    processor: Optional[BatchSpanProcessor],
) -> Optional["ContentFilteringSpanExporter"]:
    from rasa.tracing.genai.export import ContentFilteringSpanExporter

    if processor is None:
        return None
    exporter = processor.span_exporter
    return exporter if isinstance(exporter, ContentFilteringSpanExporter) else None


def exports_spans_to_studio(broker: "EventBroker", is_mantle_project: bool) -> bool:
    """Return whether spans go to Studio through *broker*.

    Args:
        broker: The event broker of the loaded agent.
        is_mantle_project: Whether the loaded agent is a Mantle project.

    Returns:
        ``True`` for a Mantle project whose broker supports telemetry.
    """
    return is_mantle_project and broker.supports_telemetry()


def _log_studio_export_skipped(broker: "EventBroker", is_mantle_project: bool) -> None:
    reason = (
        "the event broker does not support telemetry or has it turned off"
        if is_mantle_project
        else "the project is not a Mantle project"
    )
    structlogger.debug(
        "tracing.studio_sink.skipped",
        broker=type(broker).__name__,
        event_info=f"Spans are not exported to Studio: {reason}.",
    )


def _studio_keep_content(broker: "EventBroker") -> bool:
    """Return whether Studio spans carry content: never when events omit PII."""
    if broker.captures_span_content():
        return True
    if not broker.publishes_pii():
        structlogger.info(
            "tracing.studio_sink.content_disabled",
            event_info=(
                "The event broker does not publish PII (e.g. 'stream_pii: false'), "
                "so spans published to Studio carry no content either."
            ),
        )
    return False


def _retarget_studio_exporter(
    exporter: "ContentFilteringSpanExporter",
    broker: Optional["EventBroker"],
    keep_content: bool,
) -> None:
    """Point *exporter* at *broker* with content set to *keep_content*.

    Content is turned off before the broker is swapped and only turned back
    on afterwards, so no span with content is handed to a broker that does
    not publish PII, whichever way the setting changes.
    """
    from rasa.tracing.genai.broker_export import BrokerSpanExporter

    inner = exporter.inner
    exporter.keep_content = False
    if isinstance(inner, BrokerSpanExporter):
        inner.broker = broker
    exporter.keep_content = keep_content
    structlogger.debug(
        "tracing.studio_sink.broker_replaced",
        broker=type(broker).__name__ if broker is not None else None,
        capture_content=keep_content,
    )


def _ensure_langfuse_sink(
    provider: TracerProvider,
    settings: "LangfuseTracingSettings",
    langfuse_environment_name: Optional[str],
) -> None:
    """Attach the Langfuse sink to *provider* unless it is already attached.

    A sink that was not attached (invalid configuration) is retried on the
    next call.
    """
    with _sinks_lock:
        if provider in _langfuse_sinks:
            return
        if _attach_langfuse_sink(provider, settings, langfuse_environment_name):
            _langfuse_sinks.add(provider)


def _attach_langfuse_sink(
    provider: TracerProvider,
    settings: "LangfuseTracingSettings",
    langfuse_environment_name: Optional[str],
) -> bool:
    from rasa.tracing.genai.langfuse_export import (
        LangfuseSinkConfig,
        attach_langfuse_sink,
    )

    try:
        config = LangfuseSinkConfig.from_settings(
            settings, environment_override=langfuse_environment_name
        )
    except RasaException as error:
        structlogger.error(
            "tracing.langfuse_sink.not_attached",
            event_info=f"Spans are not exported to Langfuse: {error}",
        )
        return False
    attach_langfuse_sink(provider, config)
    return True


def _endpoints_service_name(endpoints_file: Optional[str]) -> Optional[str]:
    """Return the tracing ``service_name`` from *endpoints_file*, if it sets one.

    Reads the file directly rather than through the cached backend reader, so
    the backend tracer still reports the file's problems itself afterwards.
    """
    if not endpoints_file or not Path(endpoints_file).is_file():
        return None

    from rasa.shared.utils.yaml import read_yaml_file

    try:
        content = read_yaml_file(endpoints_file)
    except RasaException:
        return None
    tracing = content.get(ENDPOINTS_TRACING_KEY) if isinstance(content, dict) else None
    if not isinstance(tracing, dict):
        return None
    service_name = tracing.get(ENDPOINTS_TRACING_SERVICE_NAME_KEY)
    return str(service_name) if service_name else None


def _load_langfuse_settings(
    project_root: Path,
) -> Optional["LangfuseTracingSettings"]:
    """Return the Langfuse settings of a Mantle project, if it declares any.

    Only ``tracing:`` in ``integrations.yml`` is read. An invalid block is
    logged and leaves Langfuse off; nothing falls back to ``endpoints.yml``,
    so a typo cannot silently route spans to another Langfuse project.
    """
    from rasa.mantle.config.tracing import load_integration_tracing

    try:
        tracing = load_integration_tracing(project_root, tracer="langfuse")
    except RasaException as error:
        structlogger.error(
            "tracing.langfuse_sink.invalid_config",
            event_info=(
                f"Invalid Langfuse 'tracing:' configuration in integrations.yml: "
                f"{error}"
            ),
        )
        return None
    if tracing is None:
        return None
    return tracing.langfuse
