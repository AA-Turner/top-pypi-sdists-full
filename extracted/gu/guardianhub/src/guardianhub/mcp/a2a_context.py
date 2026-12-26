"""
A2A call context shared by the MCP server side (guardianhub.mcp.serving) and the client side
(guardianhub.clients.a2a_client), so a chain of agent-to-agent calls cannot loop.

Headers on every A2A MCP connection:
    X-A2A-Hop      how many agent-to-agent hops this call is (1 = first peer call)
    X-A2A-Caller   the calling agent
    X-A2A-Session  the mission session the call belongs to
    X-Tenant-ID    whose work it is: the peer has no other way to know (there is no default tenant)
    traceparent    W3C trace context, when an OpenTelemetry span is active

The server rejects a call whose hop is above A2A_MAX_HOPS (default 2) and remembers the inbound
hop for the request, so any A2A call a tool makes while serving it goes out as hop + 1.
"""
import contextvars
import os

HOP_HEADER = "x-a2a-hop"
CALLER_HEADER = "x-a2a-caller"
SESSION_HEADER = "x-a2a-session"
TENANT_HEADER = "x-tenant-id"

INBOUND_HOP: contextvars.ContextVar = contextvars.ContextVar("a2a_inbound_hop", default=0)
INBOUND_SESSION: contextvars.ContextVar = contextvars.ContextVar("a2a_inbound_session", default=None)


def max_hops() -> int:
    try:
        return max(1, int(os.getenv("A2A_MAX_HOPS", "2")))
    except ValueError:
        return 2


def parse_hop(value) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return 0
