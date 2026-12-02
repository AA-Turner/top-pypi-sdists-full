import base64
from typing import Any, Optional, Union, Tuple
import os

# 1. SDK Check (Brain/Muscle Separation)
try:
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, SpanExporter, SpanExportResult
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    HAS_OTEL_SDK = True
except ImportError:
    HAS_OTEL_SDK = False

from opentelemetry import trace, metrics
from opentelemetry.propagate import set_global_textmap
from opentelemetry.propagators.composite import CompositePropagator
from opentelemetry.baggage.propagation import W3CBaggagePropagator
from opentelemetry.trace.propagation.tracecontext import TraceContextTextMapPropagator
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.httpx import HTTPXClientInstrumentor

from guardianhub.config.settings import settings
from guardianhub import get_logger
from guardianhub import DEFAULT_SYSTEM_TENANT_ID

from guardianhub.observability.otel_middlewares import SovereignContextProcessor
from guardianhub.observability.trace_routing import LlmSpanExporter, configured_collector
from guardianhub.observability.filtering_exporter import FilteringSpanExporter

from opentelemetry import baggage as otel_baggage, context as otel_context

logger = get_logger(__name__)


def _langfuse_keys() -> Tuple[Optional[str], Optional[str], Optional[str]]:
    creds = settings.credentials
    get = (lambda k: creds.get(k)) if hasattr(creds, "get") else (lambda k: getattr(creds, k, None))
    return (get("LANGFUSE_PUBLIC_KEY") or os.getenv("LANGFUSE_PUBLIC_KEY"),
            get("LANGFUSE_SECRET_KEY") or os.getenv("LANGFUSE_SECRET_KEY"),
            get("LANGFUSE_PROJECT_ID") or os.getenv("LANGFUSE_PROJECT_ID"))


if HAS_OTEL_SDK:
    class LangfuseSpanExporter(SpanExporter):
        """
        OTLP exporter to Langfuse that resolves its keys on first export, not at startup.

        The keys arrive in settings.credentials from Vault after the app has started. Reading them in
        configure_instrumentation lost the race on about half the agents ("OTLP Auth failed: Keys not found"),
        and the early return left those agents with no tracer and no FastAPI/HTTPX instrumentation for the
        pod's lifetime. Spans exported before the keys exist are dropped (logged once).
        """

        def __init__(self, endpoint: str, timeout: int = 10):
            self._endpoint = endpoint
            self._timeout = timeout
            self._inner: Optional["OTLPSpanExporter"] = None
            self._warned = False

        def _exporter(self) -> Optional["OTLPSpanExporter"]:
            if self._inner is None:
                pk, sk, project_id = _langfuse_keys()
                if not (pk and sk):
                    if not self._warned:
                        self._warned = True
                        logger.warning("⏳ [OTLP] Langfuse keys not loaded yet; dropping spans until they are")
                    return None
                auth = base64.b64encode(f"{pk}:{sk}".encode()).decode()
                headers = {"Authorization": f"Basic {auth}"}
                if project_id:
                    headers["x-langfuse-project-id"] = project_id
                self._inner = OTLPSpanExporter(endpoint=self._endpoint, headers=headers, timeout=self._timeout)
                logger.info(f"✅ [OTLP] Langfuse exporter ready: endpoint={self._endpoint}, public_key={pk[:10]}...")
            return self._inner

        def export(self, spans):
            inner = self._exporter()
            return inner.export(spans) if inner else SpanExportResult.SUCCESS

        def shutdown(self):
            if self._inner:
                self._inner.shutdown()

        def force_flush(self, timeout_millis: int = 30000) -> bool:
            return self._inner.force_flush(timeout_millis) if self._inner else True


def _fastapi_request_hook(span, scope: dict[str, Any]) -> None:
    if not span or not scope:
        return

    # 1. Unified Physical Extraction
    headers = {k.decode("utf-8").lower(): v.decode("utf-8") for k, v in scope.get("headers", [])}

    user_id = headers.get("x-user-email") or headers.get("x-user-id") or headers.get("userid")
    tenant_id = headers.get("x-tenant-id")
    session_id = headers.get("x-conversation-id") or headers.get("x-session-id")

    # 2. Permanent Span Tagging (Langfuse & OTel)
    if user_id:
        span.set_attribute("langfuse.user.id", str(user_id))
        span.set_attribute("ctx.user_id", str(user_id))
    if session_id:
        span.set_attribute("langfuse.session.id", str(session_id))
        span.set_attribute("ctx.session_id", str(session_id))
    if tenant_id:
        span.set_attribute("langfuse.trace.metadata.tenant", str(tenant_id))
        span.set_attribute("ctx.tenant_id", str(tenant_id))

    # 3. 🧠 Spirit World Seeding (Baggage)
    # This ensures HTTPX and Temporal calls automatically carry the identity
    ctx = otel_context.get_current()
    if user_id: ctx = otel_baggage.set_value("user_id", user_id, ctx)
    if tenant_id: ctx = otel_baggage.set_value("tenant_id", tenant_id, ctx)
    if session_id: ctx = otel_baggage.set_value("session_id", session_id, ctx)


def configure_instrumentation(
    app,
    enable_console_export: bool = False,
    excluded_urls: str = "/health,/metrics,/portrait,/ensure,/api/v1/mission-control/lineage,/query-cypher,/v1/user,/v1/{tenant_id},GET /v1/user/{email},/v1/by-id/{tenant_id}",
    httpx_excluded_urls: Union[str, Tuple[str, ...]] = "/health,/metrics,/portrait,vectordb.guardianhub.com,graphdb.guardianhub.com",
) -> None:
    # 1️⃣ Setup Global Propagation (Crucial: Works even without SDK)
    set_global_textmap(CompositePropagator([
        TraceContextTextMapPropagator(),
        W3CBaggagePropagator()
    ]))
    logger.info("Configured Global Composite Propagator (TraceContext + Baggage)")

    if not HAS_OTEL_SDK:
        logger.warning("OpenTelemetry SDK not found. Running in Propagation-Only mode.")
        return

    from guardianhub.config.vault_manager import VaultManager
    import asyncio

    # # We use a sync-wrapper or run_until_complete if this is at entry point
    # try:
    #     vault = VaultManager()
    #     loop = asyncio.get_event_loop()
    #     # Fetch from your existing path: yantramops/tenants/system/observability/langfuse
    #     if loop.is_running():
    #         # If the loop is already humming, we use a Task or a future bridge
    #         # For instrumentation boot, we usually want to block until we have the key
    #         import nest_asyncio
    #         nest_asyncio.apply()
    #         asyncio.run(vault.sync_tenant_session(DEFAULT_SYSTEM_TENANT_ID))
    #     else:
    #         asyncio.run(vault.sync_tenant_session(DEFAULT_SYSTEM_TENANT_ID))
    #         pass
    # except Exception as e:
    #     logger.error(f"❌ Failed to anchor System identity: {e}")

    # Now, when we pull 'pk' and 'sk' below, they are valid 'system' keys
    pk = getattr(settings.credentials, "LANGFUSE_PUBLIC_KEY", os.getenv("LANGFUSE_PUBLIC_KEY"))
    sk = getattr(settings.credentials, "LANGFUSE_SECRET_KEY", os.getenv("LANGFUSE_SECRET_KEY"))
    host = getattr(settings.endpoints, "LANGFUSE_HOST", os.getenv("LANGFUSE_HOST"))
    otlp_endpoint = getattr(settings.endpoints, "LANGFUSE_HOST", os.getenv("LANGFUSE_HOST"))

    # 2️⃣ Setup Resource and Tracer Provider
    logger.info(
        f"Setting up OpenTelemetry tracer provider: service_name={settings.service.name}, "
    )
    logger.info(f'***********************{otlp_endpoint}***********************')


    
    resource = Resource.create({
        "service.name": settings.service.name,
        "deployment.environment": settings.service.environment,  # the resolved environment (prod in the cluster)
        "service.version": settings.service.version,
    })

    logger.info(
        f"Created OpenTelemetry resource: service_name={settings.service.name}, "
        f"environment={settings.service.environment}, version={settings.service.version}"
    )

    tracer_provider = TracerProvider(resource=resource)

    # 3️⃣ Register Sovereign Processor (The Tenant Mapping)
    tracer_provider.add_span_processor(SovereignContextProcessor())
    logger.debug("Registered SovereignContextProcessor for tenant-aware tracing")

    # No global span filter: it cleared span attributes for every exporter, and Tempo needs the service-to-service
    # calls it dropped. Noise filtering happens on the Langfuse path only (FilteringSpanExporter, LlmSpanExporter).

    # 4️⃣ Langfuse: LLM and agent spans (not the HTTP plumbing), keys resolved on first export
    if otlp_endpoint:
        base_otel_endpoint = f"{settings.endpoints.LANGFUSE_HOST}/api/public/otel/v1/traces"
        logger.info(f"Langfuse trace exporter: endpoint={base_otel_endpoint}, has_public_key={bool(pk)}, "
                    f"has_secret_key={bool(sk)} (resolved again on first export)")
        langfuse_exporter = LlmSpanExporter(FilteringSpanExporter(LangfuseSpanExporter(endpoint=base_otel_endpoint, timeout=10)))
        tracer_provider.add_span_processor(BatchSpanProcessor(langfuse_exporter))
    else:
        logger.warning(f"No LANGFUSE_HOST configured - LLM spans will not reach Langfuse, "
                       f"langfuse_host={settings.endpoints.get('LANGFUSE_HOST')}")

    # 5️⃣ OTel collector: every span (then Tempo). Asynchronous and best effort: a missing collector never blocks
    # requests or Langfuse.
    collector = configured_collector(settings)
    if collector:
        tracer_provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=collector, timeout=5)))
        logger.info(f"Collector trace exporter: endpoint={collector} (all spans -> Tempo)")
    else:
        logger.info("No OTEL_EXPORTER_OTLP_ENDPOINT collector configured - spans go to Langfuse only")

    trace.set_tracer_provider(tracer_provider)

    # 5️⃣ Instrument FastAPI & HTTPX
    FastAPIInstrumentor.instrument_app(
        app=app,
        tracer_provider=tracer_provider,
        excluded_urls=excluded_urls,
        server_request_hook=_fastapi_request_hook,
        http_capture_headers_server_request=["user-agent", "content-type", "x-tenant-id","x-user-email"],
        http_capture_headers_server_response=["content-type"]
    )

    excluded_urls_param = ",".join(httpx_excluded_urls) if isinstance(httpx_excluded_urls, tuple) else httpx_excluded_urls
    HTTPXClientInstrumentor().instrument(
        excluded_urls=excluded_urls_param,
        tracer_provider=tracer_provider
    )

    logger.info("Instrumentation complete: Tenant-Aware and Langfuse-Ready.")