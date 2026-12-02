"""Standardized FastAPI utilities for GuardianHub Microservices."""
import os
import uuid
import time
from datetime import datetime
from typing import Any, Dict, Tuple, List, Optional

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from guardianhub.services import ServiceFlavor, TenantContainerRegistry
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from fastapi.responses import RedirectResponse

from guardianhub.config.settings import settings
from guardianhub.logging.logging import get_logger
from guardianhub.observability.instrumentation import configure_instrumentation
from guardianhub.observability.otel_middlewares import build_sovereign_context
from .app_state import AppState
from .metrics import setup_metrics, get_metrics_registry
from opentelemetry import propagate, context


logger = get_logger(__name__)


async def hydrate_tenant_container(
    request: Request,
    flavors: Optional[List[ServiceFlavor]] = None
) -> Tuple[Any, Any]:
    """
    Hydrate tenant-specific container and agent service.
    
    This method extracts tenant_id from the request, retrieves the base container
    from the registry, wraps it in SutramServiceContainer, and creates an AgentService.
    
    Args:
        request: FastAPI Request object (used to extract tenant_id from headers)
        flavors: List of service flavors to initialize. Defaults to CORE, KNOWLEDGE, PERSISTENCE.
    
    Returns:
        Tuple of (sutram_container, agent_service)
    
    Raises:
        RuntimeError: If container hydration fails
    """
    if flavors is None:
        flavors = [ServiceFlavor.CORE, ServiceFlavor.KNOWLEDGE, ServiceFlavor.PERSISTENCE]

    from opentelemetry import baggage
    from guardianhub import DEFAULT_SYSTEM_TENANT_ID

    tenant_id = request.headers.get("X-Tenant-ID") or baggage.get_baggage("tenant_id") or DEFAULT_SYSTEM_TENANT_ID

    # Check if we already did this in a previous middleware to avoid duplicate boots
    if hasattr(request.state, 'container') and request.state.container:
        return request.state.container
    
    try:
        # 1. Get the Raw Infrastructure (Base Well)
        base_container = await TenantContainerRegistry.get_container(
            tenant_id=tenant_id,
            flavors=flavors
        )

        return base_container

    except Exception as e:
        logger.error(f"❌ Failed to hydrate container for tenant {tenant_id}: {e}", exc_info=True)
        raise RuntimeError(f"Container hydration failed for tenant {tenant_id}: {e}") from e


# WEBHOOK: a webhook URL is itself the credential (the Discord compliance webhook was printed in full, token included)
_SECRET_HINTS = ("TOKEN", "SECRET", "PASSWORD", "PASSWD", "KEY", "CREDENTIAL", "WEBHOOK")
# Credential-bearing URL shapes whatever the setting is called: Discord/Slack webhooks, ?token=/?key= parameters
_SECRET_URL_PATTERNS = (
    (r"(/api/webhooks/\d+/)[\w-]+", r"\1****"),
    (r"(hooks\.slack\.com/services/)[\w/]+", r"\1****"),
    (r"([?&](?:token|key|apikey|api_key|access_token|secret)=)[^&\s]+", r"\1****"),
)


def _mask_secret(name: str, value) -> str:
    """Mask secret-looking banner values; strip user:password from URLs."""
    import re

    text = "" if value is None else str(value)
    if any(h in name.upper() for h in _SECRET_HINTS):
        return "****" if text else ""
    text = re.sub(r"(://[^:/@\s]+):[^@/\s]+@", r"\1:****@", text)
    for pattern, repl in _SECRET_URL_PATTERNS:
        text = re.sub(pattern, repl, text, flags=re.IGNORECASE)
    return text


def _format_endpoints_banner(endpoints: 'ServiceEndpoints') -> str:
    """Format the endpoints section of the banner."""
    # Get all endpoint fields, excluding special ones
    endpoint_fields = {
        k: getattr(endpoints, k)
        for k in endpoints.model_fields
        if not k.startswith('_') and k not in ['model_config', 'model_fields']
    }

    # Add any extra fields
    if hasattr(endpoints, '__pydantic_extra__'):
        endpoint_fields.update(endpoints.__pydantic_extra__)

    # Sort by key for consistent display
    sorted_endpoints = sorted(endpoint_fields.items(), key=lambda x: x[0])

    # Format each endpoint line (never print secrets: tokens, passwords, keys, credentials in URLs)
    lines = []
    for name, value in sorted_endpoints:
        if name == 'ENVIRONMENT':
            continue  # Already shown at the top
        display_name = name.replace('_', ' ').title()
        lines.append(f"║   • {display_name}: {_mask_secret(name, value):<40} ║")

    return '\n'.join(lines) if lines else "║   No endpoints configured"


def initialize_guardian_app(app: FastAPI, enable_observability: bool = True) -> None:
    """
    The 'Golden Path' for service initialization.

    This single call handles:
    1. Settings & Env discovery
    2. OpenTelemetry Tracing (Incoming & Outgoing)
    3. Prometheus Metrics setup
    4. Custom GuardianHub Middleware (Tracing, Timing, Logging)
    5. Standardized Health & Metrics endpoints
    """
    # 1. Initialize App State
    app_state = AppState()
    app_state.set("startup_time", datetime.now())
    app_state.set("active_requests", 0)
    app_state.set("total_requests", 0)
    app.state.app_state = app_state

    # Format endpoints
    endpoints_section = _format_endpoints_banner(settings.endpoints)

    banner = f"""
        ╔════════════════════════════════════════════════════════════════╗
        ║  GUARDIANHUB SDK INITIALIZED                                   ║
        ╠════════════════════════════════════════════════════════════════╣
        ║ SERVICE:     {settings.service.name:<49} ║
        ║ ENVIRONMENT: {settings.service.environment:<49} ║
        ╠════════════════════════════════════════════════════════════════╣
        ║ ENDPOINTS:                                                     ║
        {endpoints_section}
        ╚════════════════════════════════════════════════════════════════╝
        """
    for line in banner.strip().split('\n'):
        logger.info(line)

    # 2. Configure OpenTelemetry (OTEL)
    # Automatically uses settings.endpoints.OTEL_EXPORTER_OTLP_ENDPOINT

    if enable_observability:
        logger.info("🛡️ Observability enabled: Configuring OTel and Standard Middleware.")
        # Configure OpenTelemetry
        configure_instrumentation(app)

        # Setup Prometheus Metrics
        metrics_map = setup_metrics(settings.service.name)

        # Add Standard Middleware (Tracing, Timing, Logging)
        _add_standard_middleware(app, metrics_map, app_state)
    else:
        logger.warning("⚠️ Observability disabled: Skipping OTel and Standard Middleware for this service.")
        _add_default_cors(app)

    # 5. Attach System Endpoints (/health, /metrics)
    _attach_system_endpoints(app, app_state)

    logger.info(f"YantramOps Service [{settings.service.name}] successfully initialized.")

def _add_default_cors(app: FastAPI) -> None:
    """A CORS middleware only where it can help. Since 73d96bc dropped allow_origins=["*"], the SDK's middleware
    allowed NO origin; added after a service's own CORSMiddleware it ran outermost and answered every browser
    preflight 400 "Disallowed CORS origin" (tenant, consent-management). Now:
      * the app already has a CORSMiddleware -> the service owns CORS, nothing is added
      * else CORS_ALLOW_ORIGINS (comma-separated) is set -> those origins, with credentials
      * else nothing (an origin-less CORS middleware only rejects)."""
    if any(getattr(m, "cls", None) is CORSMiddleware for m in getattr(app, "user_middleware", [])):
        logger.debug("CORS: the service registered its own CORSMiddleware; SDK adds none")
        return
    origins = [o.strip().rstrip("/") for o in os.getenv("CORS_ALLOW_ORIGINS", "").split(",") if o.strip()]
    if not origins:
        logger.debug("CORS: no CORS_ALLOW_ORIGINS; SDK adds no CORS middleware")
        return
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    logger.info(f"CORS: allowing {origins}")


def _add_standard_middleware(app: FastAPI, metrics: Dict[str, Any], app_state: AppState):
    """Internal: Configures CORS and Observability logic."""

    _add_default_cors(app)

    # In fastapi_utils.py -> _add_standard_middleware
    # 🛡️ THE ONLY IDENTITY GATEKEEPER
    from guardianhub.observability.otel_middlewares import sovereign_identity_middleware
    app.middleware("http")(sovereign_identity_middleware)

    @app.middleware("http")
    async def observability_middleware(request: Request, call_next):
        # Skip logic for internal paths
        logger.debug(f"Found URL in Observability Middleware {request.url}")
        if request.url.path.startswith("/mcp") or request.url.path in ["/health", "/metrics"]:
            return await call_next(request)

        # Start tracking
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        start_time = time.time()


        metrics['active_requests'].inc()
        app_state.increment("active_requests")
        app_state.increment("total_requests")

        try:
            response = await call_next(request)

            # Calculate Duration
            duration_ms = (time.time() - start_time) * 1000

            # Update Prometheus
            metrics['request_latency'].labels(
                method=request.method,
                endpoint=request.url.path
            ).observe(duration_ms / 1000)

            metrics['request_count'].labels(
                method=request.method,
                endpoint=request.url.path,
                status_code=response.status_code
            ).inc()

            # Add Standard Headers
            response.headers["X-Process-Time"] = f"{duration_ms:.2f}ms"
            response.headers["X-Request-ID"] = request_id

            logger.debug(
                f"{request.method} {request.url.path} | "
                f"Status: {response.status_code} | "
                f"Time: {duration_ms:.2f}ms"
            )
            return response

        except Exception as e:
            logger.error(f"Uncaught Exception in {request.url.path}: {str(e)}", exc_info=True)
            raise
        finally:
            metrics['active_requests'].dec()
            app_state.decrement("active_requests")

    @app.middleware("http")
    async def baggage_middleware(request, call_next):
        # 1. Physical Extraction
        if request.url.path.startswith("/mcp"):
            return await call_next(request)

        from opentelemetry import baggage as otel_baggage, context as otel_context


        tenant_id = request.headers.get("X-Tenant-ID")

        # 2. Build the DNA (Spirit World)
        ctx = otel_context.get_current()
        if tenant_id:
            ctx = otel_baggage.set_value("tenant_id", tenant_id, ctx)
            request.state.tenant_id = tenant_id

        # 3. Secure Attachment
        # This token must be detached to prevent identity bleed between requests
        token = otel_context.attach(ctx)
        try:
            return await call_next(request)
        finally:
            otel_context.detach(token)

def _attach_system_endpoints(app: FastAPI, app_state: AppState):
    """Internal: Sets up the /health and /metrics routes."""

    @app.get("/favicon.ico", include_in_schema=False)
    async def favicon():
        return Response(status_code=204)  # 👈 Prevents 404 noise in access logs

    
    @app.get("/health", tags=["System"])
    async def health():
        startup_time = app_state.get("startup_time")
        uptime = (datetime.now() - startup_time).total_seconds()
        return {
            "status": "healthy",
            "service": settings.service.name,
            "environment": settings.service.environment,
            "version": settings.service.id.split('-')[-1], # Example version extraction
            "uptime_seconds": int(uptime),
            "stats": {
                "active_requests": app_state.get("active_requests", 0),
                "total_requests": app_state.get("total_requests", 0)
            }
        }

    @app.get("/", include_in_schema=False)
    async def root_to_docs():
        """Redirects root to API documentation (PRESERVED)"""
        return RedirectResponse(url="/docs")  # 👈 Changed from /api/docs to /docs

    @app.get("/metrics", tags=["System"])
    async def metrics():
        registry = get_metrics_registry()
        return Response(
            content=generate_latest(registry),
            media_type=CONTENT_TYPE_LATEST
        )