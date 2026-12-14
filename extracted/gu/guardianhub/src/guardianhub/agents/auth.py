# guardianhub/agents/auth.py
"""
Caller authentication for agent microservices (SovereignSpecialistBase routes).

Every /v1/mission/* request is checked against the tenant service before the tenant container
is hydrated:

    * a USER session token (Authorization: Bearer <db_name>:<token>, forwarded by Sutram / the UI), or
    * another AGENT's key (X-Agent-Key: ya_...), for agent-to-agent calls,

must be valid, X-Tenant-ID must match the token's tenant, and that tenant must be subscribed to
THIS agent (tenant service: /v1/tenants/{id}/agents).

Configuration (env or GH_* settings):
    GH_CREDENTIALS__AGENT_API_KEY   this agent's key, issued by POST /v1/agent-registry
    GH_ENDPOINTS__TENANT_URL        tenant service base URL
    AGENT_AUTH_MODE                 off | warn (default) | enforce
    AGENT_AUTH_CACHE_SECONDS        positive-result cache TTL (default 60)
    AGENT_TENANTS                   tenants to start workers for, overriding subscriptions (resolve_worker_tenants)
    AGENT_FALLBACK_TENANTS          tenants to serve when subscriptions cannot be read

`warn` logs what *would* be rejected and lets the request through, so callers can be migrated
before switching to `enforce`.
"""
import hashlib
import os
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx
from fastapi import HTTPException, Request

from guardianhub import get_logger
from guardianhub.config.settings import settings

logger = get_logger(__name__)

AGENT_KEY_HEADER = "X-Agent-Key"
_NEGATIVE_TTL_SECONDS = 10
_cache: Dict[str, Tuple[float, Dict[str, Any]]] = {}


def auth_mode() -> str:
    mode = os.getenv("AGENT_AUTH_MODE", "warn").strip().lower()
    return mode if mode in ("off", "warn", "enforce") else "warn"


def agent_api_key() -> Optional[str]:
    return settings.credentials.get("AGENT_API_KEY") or os.getenv("AGENT_API_KEY")


def tenant_service_url() -> str:
    url = settings.endpoints.get("TENANT_URL") or os.getenv("TENANT_SERVICE_URL") or "http://localhost:8035"
    return str(url).rstrip("/")


def agent_auth_headers() -> Dict[str, str]:
    """Headers identifying THIS agent on outbound agent-to-agent / agent-to-platform calls."""
    key = agent_api_key()
    return {AGENT_KEY_HEADER: key} if key else {}


SERVICE_KEY_HEADER = "X-Service-Key"


def platform_service_key() -> Optional[str]:
    """A platform service's key (Sutram and other non-agent services): PLATFORM_SERVICE_KEY, else the
    tool-registry service key they already hold (same platform-service-keys secret)."""
    key = (os.getenv("PLATFORM_SERVICE_KEY") or os.getenv("TOOL_REGISTRY_SERVICE_KEY") or "").strip()
    return key or None


def caller_auth_headers() -> Dict[str, str]:
    """This caller's identity for tenant-service reads: its agent key, else the platform service key."""
    headers = agent_auth_headers()
    if headers:
        return headers
    key = platform_service_key()
    return {SERVICE_KEY_HEADER: key} if key else {}


@dataclass
class AgentPrincipal:
    principal_type: str                    # "user" | "agent"
    tenant_id: Optional[str]
    user_id: Optional[str] = None
    user_email: Optional[str] = None
    role_name: Optional[str] = None
    is_system_admin: bool = False
    caller_agent: Optional[str] = None
    tenant_config: Dict[str, Any] = field(default_factory=dict)


class AgentAuthUnavailable(Exception):
    """The tenant service could not be asked (network error / this agent's key rejected)."""


def _cache_key(token: Optional[str], caller_key: Optional[str], tenant_id: Optional[str]) -> str:
    return hashlib.sha256(f"{token or ''}|{caller_key or ''}|{tenant_id or ''}".encode()).hexdigest()


async def introspect(token: Optional[str], caller_key: Optional[str], tenant_id: Optional[str]) -> Dict[str, Any]:
    key = _cache_key(token, caller_key, tenant_id)
    hit = _cache.get(key)
    now = time.monotonic()
    if hit and hit[0] > now:
        return hit[1]

    own_key = agent_api_key()
    if not own_key:
        raise AgentAuthUnavailable("this agent has no AGENT_API_KEY (GH_CREDENTIALS__AGENT_API_KEY)")

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(
                f"{tenant_service_url()}/v1/agent-auth/introspect",
                json={"tenant_id": tenant_id, "token": token, "caller_agent_key": caller_key},
                headers={AGENT_KEY_HEADER: own_key},
            )
    except httpx.HTTPError as e:
        raise AgentAuthUnavailable(f"tenant service unreachable at {tenant_service_url()}: {e}") from e

    if resp.status_code == 401:
        raise AgentAuthUnavailable("tenant service rejected this agent's AGENT_API_KEY")
    if resp.status_code >= 400:
        raise AgentAuthUnavailable(f"introspection failed: HTTP {resp.status_code}")

    result = resp.json()
    ttl = int(os.getenv("AGENT_AUTH_CACHE_SECONDS", "60")) if result.get("active") else _NEGATIVE_TTL_SECONDS
    _cache[key] = (now + ttl, result)
    if len(_cache) > 5000:  # crude bound
        for k in [k for k, (exp, _) in _cache.items() if exp <= now]:
            _cache.pop(k, None)
    return result


_CREDENTIAL_REASONS = {"no_credentials", "invalid_token", "invalid_caller_agent_key"}


async def authorize_request(request: Request, x_tenant_id: Optional[str]) -> Optional[AgentPrincipal]:
    """
    FastAPI-level check for an incoming agent request. Sets request.state.principal on success.
    In warn mode, failures are logged and None is returned; in enforce mode they raise.
    """
    mode = auth_mode()
    if mode == "off":
        return None

    token = (request.headers.get("Authorization") or "").strip() or None
    caller_key = (request.headers.get(AGENT_KEY_HEADER) or "").strip() or None

    status_code, problem, principal = 401, None, None
    if not token and not caller_key:
        problem = "no_credentials"
    else:
        try:
            res = await introspect(token, None if token else caller_key, x_tenant_id)
        except AgentAuthUnavailable as e:
            status_code, problem = 503, str(e)
        else:
            if not res.get("active"):
                problem = res.get("reason") or "inactive"
                status_code = 401 if problem in _CREDENTIAL_REASONS else 403
            elif x_tenant_id and res.get("tenant_id") and res["tenant_id"] != x_tenant_id:
                status_code, problem = 403, "tenant_mismatch"
            else:
                user = res.get("user") or {}
                principal = AgentPrincipal(
                    principal_type=res.get("principal_type") or "user",
                    tenant_id=res.get("tenant_id") or x_tenant_id,
                    user_id=user.get("id"),
                    user_email=user.get("email"),
                    role_name=user.get("role_name"),
                    is_system_admin=bool(user.get("is_system_admin")),
                    caller_agent=res.get("caller_agent"),
                    tenant_config=res.get("tenant_config") or {},
                )

    if principal:
        request.state.principal = principal
        return principal

    agent = getattr(settings.specialist, "agent_name", "agent")
    msg = f"[AGENT_AUTH:{mode}] {agent} {request.method} {request.url.path} tenant={x_tenant_id}: {problem}"
    if mode == "enforce":
        logger.warning(f"🚫 {msg}")
        detail = "Agent authentication unavailable" if status_code == 503 else f"Not authorized: {problem}"
        raise HTTPException(status_code=status_code, detail=detail)
    logger.warning(f"⚠️ {msg} (allowed: AGENT_AUTH_MODE=warn)")
    return None


async def _fetch_subscribed_tenants(key: str) -> List[str]:
    """The tenant service's answer for this agent; raises when it cannot be read."""
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{tenant_service_url()}/v1/agent-auth/tenants", headers={AGENT_KEY_HEADER: key})
    resp.raise_for_status()
    return [t["tenant_id"] for t in resp.json()]


async def get_subscribed_tenants(fallback: Optional[List[str]] = None) -> List[str]:
    """
    Tenant ids subscribed to THIS agent, for starting one Temporal worker per tenant at startup:

        active_tenants = await get_subscribed_tenants(fallback=["testing3"])

    Falls back to `fallback` (or AGENT_FALLBACK_TENANTS, comma-separated) if the tenant service
    can't be reached or the agent has no key yet.
    """
    fallback = fallback if fallback is not None else [
        t.strip() for t in os.getenv("AGENT_FALLBACK_TENANTS", "").split(",") if t.strip()
    ]
    key = agent_api_key()
    if not key:
        logger.warning(f"⚠️ No AGENT_API_KEY; using fallback tenants {fallback}")
        return fallback
    try:
        tenants = await _fetch_subscribed_tenants(key)
        logger.info(f"🏢 Subscribed tenants for {settings.specialist.agent_name}: {tenants}")
        return tenants
    except Exception as e:
        logger.error(f"❌ Could not fetch subscribed tenants ({e}); using fallback {fallback}")
        return fallback


_TENANT_ID = re.compile(r"^[a-z][a-z0-9_-]{2,59}$")   # the tenant service's rule (validate_tenant_id)


def _tenant_list(raw: str, source: str) -> List[str]:
    out: List[str] = []
    for t in (x.strip() for x in (raw or "").split(",")):
        if not t:
            continue
        if not _TENANT_ID.fullmatch(t):
            raise ValueError(f"{source}: '{t}' is not a tenant id (3-60 of a-z 0-9 _ -, starting with a letter)")
        if t not in out:
            out.append(t)
    return out


def explicit_tenants() -> List[str]:
    """AGENT_TENANTS (comma-separated), validated; [] when unset."""
    return _tenant_list(os.getenv("AGENT_TENANTS", ""), "AGENT_TENANTS")


async def resolve_worker_tenants(default: Sequence[str] = ("testing3",)) -> List[str]:
    """
    The tenants this agent starts Temporal workers for (one per tenant, in the namespace of the same name):

        active_tenants = await resolve_worker_tenants(default=["testing3"])

    1. AGENT_TENANTS, when set: exactly these (a developer pinning `dev`, or an operator overriding).
    2. With a key (GH_CREDENTIALS__AGENT_API_KEY): exactly what the tenant service answers, which follows the
       agent's tier (system: every active tenant; operator: the operator tenant; product: its subscriptions).
       An empty answer means no workers: an agent nobody uses serves nobody.
    3. AGENT_FALLBACK_TENANTS, when set: only for an agent without a key, or when the tenant service cannot be
       read (logged as an outage).
    4. `default`: the list the agent served before subscriptions.
    """
    pinned = explicit_tenants()
    if pinned:
        logger.info(f"🏢 Worker tenants {pinned} (AGENT_TENANTS)")
        return pinned
    fallback = _tenant_list(os.getenv("AGENT_FALLBACK_TENANTS", ""), "AGENT_FALLBACK_TENANTS") or _tenant_list(
        ",".join(default), "default tenants")
    key = agent_api_key()
    if key:
        try:
            answer = await _fetch_subscribed_tenants(key)
        except Exception as e:
            logger.error(f"❌ [OUTAGE] Tenant service unreadable for {settings.specialist.agent_name} ({e}); "
                         f"serving fallback {fallback} until it answers")
            return fallback
        subscribed = [t for t in answer if _TENANT_ID.fullmatch(str(t))]
        if subscribed:
            logger.info(f"🏢 Worker tenants {subscribed} (subscriptions)")
        else:
            logger.warning(f"⚠️ {settings.specialist.agent_name} serves no tenant (no subscription, and its tier "
                           f"gives it none): starting no workers")
        return subscribed
    else:
        logger.info(f"🏢 Worker tenants {fallback} (fallback: no agent key, so no subscriptions)")
    return fallback
