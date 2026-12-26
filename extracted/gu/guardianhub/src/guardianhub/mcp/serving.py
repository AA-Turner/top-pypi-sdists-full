"""
Serving a domain agent's MCP tools to the mesh (OpenClaw, Sutram) - the one supported way.

    from guardianhub.mcp.serving import mcp_sse_app
    app.mount("/mcp", mcp_sse_app(mcp_server))          # -> GET /mcp/sse, POST /mcp/messages/

Why this exists: mcp 2.x switches on DNS-rebinding protection with a localhost-only Host allowlist
when `sse_app()` is called without settings, so every in-cluster caller got 421 Misdirected Request.
Each agent had copied its own TransportSecuritySettings (often with another service's host and
port) and then not passed it in. These helpers build the settings from the service's own name.

Transport is SSE because that is what the OpenClaw gateway config speaks for every agent.
"""
from __future__ import annotations

import os
from typing import Any, Iterable, Optional

from mcp.server.transport_security import TransportSecuritySettings

from guardianhub import get_logger

logger = get_logger(__name__)

DEFAULT_NAMESPACE = "yantram-agents"


def _service_host() -> str:
    """Kubernetes Service name of this agent: MCP_SERVICE_HOST, else GH_SERVICE__NAME (settings.service.name)."""
    explicit = os.getenv("MCP_SERVICE_HOST", "").strip()
    if explicit:
        return explicit
    from guardianhub.config.settings import settings

    return settings.service.name


def cluster_transport_security(
    service_host: Optional[str] = None,
    namespace: Optional[str] = None,
    extra_hosts: Optional[Iterable[str]] = None,
) -> TransportSecuritySettings:
    """
    DNS-rebinding protection that accepts this service's cluster DNS names on any port.

    Allowed Host headers: <svc>, <svc>.<ns>, <svc>.<ns>.svc, <svc>.<ns>.svc.cluster.local,
    localhost and 127.0.0.1 (each with and without a port), plus MCP_ALLOWED_HOSTS
    (comma-separated; "host:*" = any port) and `extra_hosts`.
    Requests carrying an Origin header (browsers) are refused; server-to-server calls send none.
    """
    host = service_host or _service_host()
    ns = namespace or os.getenv("POD_NAMESPACE", DEFAULT_NAMESPACE)
    names = (host, f"{host}.{ns}", f"{host}.{ns}.svc", f"{host}.{ns}.svc.cluster.local", "localhost", "127.0.0.1")
    allowed = [f"{name}{port}" for name in names for port in ("", ":*")]
    allowed += [h.strip() for h in os.getenv("MCP_ALLOWED_HOSTS", "").split(",") if h.strip()]
    allowed += list(extra_hosts or [])
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=allowed,
        allowed_origins=[],
    )


class A2AHopGuard:
    """
    ASGI middleware: refuses an A2A call that has gone more than A2A_MAX_HOPS agents deep (508 Loop
    Detected) and records the inbound hop/session for the request, so A2A calls made while serving it
    go out as hop + 1 (guardianhub.mcp.a2a_context). Calls without A2A headers (OpenClaw) pass as hop 0.
    A peer's call runs for the tenant it names, as baggage: the tool has no other way to know whose work it is.
    """

    def __init__(self, app: Any):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        from guardianhub.mcp.a2a_context import (HOP_HEADER, INBOUND_HOP, INBOUND_SESSION, SESSION_HEADER,
                                                  TENANT_HEADER, max_hops, parse_hop)
        headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers") or []}
        hop = parse_hop(headers.get(HOP_HEADER))
        if hop > max_hops():
            logger.warning(f"🔁 [A2A] Refused hop {hop} > {max_hops()} from {headers.get('x-a2a-caller')}")
            body = f"A2A hop limit exceeded ({hop} > {max_hops()})".encode()
            await send({"type": "http.response.start", "status": 508,
                        "headers": [(b"content-type", b"text/plain"), (b"content-length", str(len(body)).encode())]})
            await send({"type": "http.response.body", "body": body})
            return
        hop_token = INBOUND_HOP.set(hop)
        session_token = INBOUND_SESSION.set(headers.get(SESSION_HEADER))
        tenant, tenant_token = (headers.get(TENANT_HEADER) or "").strip(), None
        if hop and tenant:
            from opentelemetry import baggage, context
            tenant_token = context.attach(baggage.set_baggage("tenant_id", tenant))
        try:
            return await self.app(scope, receive, send)
        finally:
            INBOUND_HOP.reset(hop_token)
            INBOUND_SESSION.reset(session_token)
            if tenant_token is not None:
                context.detach(tenant_token)


class SingleResponseGuard:
    """
    ASGI middleware: lets one response through per request and drops any second one.

    mcp's sse_app routes GET /sse through a Starlette endpoint that streams the SSE response itself
    and then returns `Response()`. When the client disconnects, Starlette sends that empty 200
    (content-length 0) after the stream has already finished, and uvicorn raises
    "AssertionError: Unexpected message: {'type': 'http.response.start', ...}" and logs
    "Exception in ASGI application". It happened on every SSE disconnect in every agent, and the
    CNN and AIOps took it for a fault in the agent (http_response_start / asgi_application).

    Dropping the duplicate is not enough when the SSE stream ended without its final chunk (client gone):
    the first response is then never completed, and uvicorn logs "ASGI callable returned without
    completing response" instead (~4 a minute per agent). The guard closes it with an empty final body.
    """

    def __init__(self, app: Any):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            return await self.app(scope, receive, send)
        started = False
        completed = False
        dropping = False

        async def guarded_send(message):
            nonlocal started, completed, dropping
            kind = message.get("type")
            if kind == "http.response.start":
                if started:
                    dropping = True
                    if not completed:  # close the first response instead of leaving it open
                        completed = True
                        await send({"type": "http.response.body", "body": b"", "more_body": False})
                    return
                started = True
            elif kind == "http.response.body":
                if dropping:
                    return
                if not message.get("more_body", False):
                    completed = True
            await send(message)

        return await self.app(scope, receive, guarded_send)


def mcp_sse_app(mcp_server: Any, service_host: Optional[str] = None, **security_kwargs: Any):
    """SSE ASGI app for `mcp_server` with cluster transport security and the A2A hop guard. Mount it at /mcp."""
    security = cluster_transport_security(service_host, **security_kwargs)
    logger.info(
        f"🔌 [MCP] SSE app for {getattr(mcp_server, 'name', 'mcp')} "
        f"(hosts: {', '.join(h for h in security.allowed_hosts if h.endswith('.svc.cluster.local:*'))})"
    )
    return A2AHopGuard(SingleResponseGuard(mcp_server.sse_app(transport_security=security)))


def mount_mcp(app: Any, mcp_server: Any, path: str = "/mcp", service_host: Optional[str] = None) -> None:
    """app.mount(path, mcp_sse_app(...)): tools at <path>/sse and <path>/messages/."""
    app.mount(path, mcp_sse_app(mcp_server, service_host))
