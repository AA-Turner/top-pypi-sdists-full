"""
Which OpenClaw a call goes to: one per tenant, whoever runs it.

OpenClaw keeps files and sessions on its disk and has no separation between customers, so each tenant gets its own
(guardianhub docs/plans/active/openclaw-per-tenant-2027-01-01.md). This is the one place that decides which:

    OPENCLAW_SHARED_TENANTS    the tenants that use the shared OpenClaw of this installation, by comma. Default `*`:
                               all of them, and nothing is looked up. `testing3`: only that one. Empty: nobody.

Every other tenant has its own OpenClaw as a connection in tool-registry, given to the agent with the capability
`agents.run`, like its Loki or Telegram:

    who may use it, and its keys   the connection: OPENCLAW_GATEWAY_TOKEN and OPENCLAW_DEVICE_ID, _PUBLIC_KEY,
                                   _PRIVATE_KEY at its Vault path
    where it is                    settings.consul_service: an OpenClaw we run. Consul has its address while it is ready.
                                   Its Service carries the tag `openclaw` and the meta `tenant`
                                   endpoint_url: an OpenClaw reached from outside, over https. When its certificate comes
                                   from a private authority, settings.ca_certificate is that authority's (PEM, public)

A tenant whose own OpenClaw cannot be found gets an error (GatewayUnknown). It never gets the shared one or another
tenant's, and another gateway's keys are never tried on it.
"""
import hashlib
import os
import ssl
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List, Mapping, Optional, Tuple
from urllib.parse import urlsplit

import httpx

from guardianhub import get_logger
from guardianhub.config.settings import settings
from guardianhub.tenancy import current_tenant

logger = get_logger(__name__)

CAPABILITY = "agents.run"
CONSUL_TAG = "openclaw"
LOOKUP_TIMEOUT_S = 5.0
KEEP_S = 600.0                  # how long the last answer serves while tool-registry, Vault or Consul do not answer
TOKEN = "OPENCLAW_GATEWAY_TOKEN"
DEVICE = ("OPENCLAW_DEVICE_ID", "OPENCLAW_DEVICE_PUBLIC_KEY", "OPENCLAW_DEVICE_PRIVATE_KEY")

# The in-cluster Service. "guardianhub:18789" (the old default) only answered through a port-forward on the host.
CLUSTER_GATEWAY_HTTP_URL = "http://openclaw-gateway.yantram-gate.svc.cluster.local:18789"


class GatewayUnknown(LookupError):
    """The tenant's OpenClaw cannot be used, and no other one may be used for it."""


class _NoAnswer(Exception):
    """What knows the gateway did not answer: not the same as a no."""


@dataclass(frozen=True)
class Gateway:
    """One OpenClaw and this client's keys for it. The keys are left out of its text form."""
    name: str
    http_url: str
    ws_urls: Tuple[str, ...]
    token: str = field(repr=False)
    device_id: str = field(repr=False)
    public_key: str = field(repr=False)
    private_key: str = field(repr=False)
    tenant: Optional[str] = None            # None: the shared one
    ca: Optional[str] = field(default=None, repr=False)     # the private authority its certificate comes from

    def same_as(self, other: Optional["Gateway"]) -> bool:
        return other is not None and (self.tenant, self.ws_urls) == (other.tenant, other.ws_urls)

    def ssl_context(self) -> Optional[ssl.SSLContext]:
        """Who may sign its certificate: the public authorities, and the connection's own. None: not over https."""
        if not self.http_url.startswith("https://"):
            return None
        context = ssl.create_default_context()
        if self.ca:
            context.load_verify_locations(cadata=self.ca)
        return context

    def headers(self) -> Dict[str, str]:
        headers = {"Authorization": f"Bearer {self.token}"}
        if self.http_url.startswith("http://"):         # ours, inside the cluster: it only accepts its own local name
            headers.update({"Origin": "http://localhost:18789", "Host": "localhost:18789"})
        return headers


def fingerprint(token: Optional[str]) -> str:
    """'set (sha256:ab12cd34, 43 chars)' / 'NOT SET': enough to compare which token two services use, nothing to
    authenticate with."""
    if not token:
        return "NOT SET"
    return f"set (sha256:{hashlib.sha256(token.encode()).hexdigest()[:8]}, {len(token)} chars)"


# ── The shared one ──────────────────────────────────────────────────────────────────────────────────────────────────

def _credential(name: str) -> str:
    return settings.credentials.get(name) or os.getenv(name, "") or ""


def _setting(name: str) -> Optional[str]:
    try:
        return settings.endpoints.get(name)
    except Exception:
        return getattr(settings.endpoints, name, None)


def ws_from_http(url: str) -> str:
    url = url.rstrip("/")
    if url.startswith("https://"):
        url = "wss://" + url[len("https://"):]
    elif url.startswith("http://"):
        url = "ws://" + url[len("http://"):]
    return url if url.endswith("/ws") else url + "/ws"


def gateway_ws_candidates() -> List[str]:
    """
    WebSocket URLs of the shared gateway to try, in order: an explicit GATEWAY_WS_URL (env, then settings); one derived
    from OPENCLAW_GATEWAY_URL (the setting survives GH_ENDPOINTS__* env overrides, which drop the config file's other
    endpoint keys, so GATEWAY_WS_URL was always missing in-cluster); then the cluster Service.
    """
    raw = [os.getenv("GATEWAY_WS_URL"), _setting("GATEWAY_WS_URL")]
    for http in (_setting("GATEWAY_HTTP_URL"), _setting("OPENCLAW_GATEWAY_URL"), CLUSTER_GATEWAY_HTTP_URL):
        if http:
            raw.append(ws_from_http(http))
    return list(dict.fromkeys(u for u in raw if u))


def shared_gateway() -> Gateway:
    http = (os.getenv("GATEWAY_HTTP_URL") or _setting("GATEWAY_HTTP_URL") or _setting("OPENCLAW_GATEWAY_URL")
            or CLUSTER_GATEWAY_HTTP_URL).rstrip("/")
    return Gateway("shared", http, tuple(gateway_ws_candidates()), _credential(TOKEN), *map(_credential, DEVICE))


def shared_tenants() -> FrozenSet[str]:
    return frozenset(t.strip() for t in os.getenv("OPENCLAW_SHARED_TENANTS", "*").split(",") if t.strip())


# ── A tenant's own ──────────────────────────────────────────────────────────────────────────────────────────────────

_known: Dict[str, Tuple[float, float, Gateway]] = {}        # tenant -> (good until, asked at, gateway)
_reported: set = set()
_consul: Any = None


def forget() -> None:
    _known.clear()
    _reported.clear()


def _caller() -> str:
    """The first code outside this package: who has to say which tenant it works for."""
    frame = sys._getframe(1)
    while frame and f"{os.sep}guardianhub{os.sep}" in frame.f_code.co_filename:
        frame = frame.f_back
    return f"{os.path.basename(frame.f_code.co_filename)}:{frame.f_lineno}" if frame else "unknown"


def _tenant(given: Tuple[Any, ...]) -> Optional[str]:
    """The mission's tenant first: whoever made the client, the files are the mission's."""
    from guardianhub.agents.mission_stop import WORK
    work = WORK.get()
    return current_tenant(work.tenant if work else None, *given)


async def gateway_for(*given: Any) -> Gateway:
    """The OpenClaw for the tenant of the running mission, else the tenant given, else that of the running code."""
    tenant, shared = _tenant(given), shared_tenants()
    if not tenant:
        where = _caller()
        if "*" not in shared:
            raise GatewayUnknown(f"no tenant is known for this OpenClaw call ({where}), so there is no gateway for it")
        if where not in _reported:
            _reported.add(where)
            logger.warning(f"⚠️ [OPENCLAW_GATEWAY] {where}: no tenant known for this call, the shared gateway is used. "
                           f"It stops working once tenants have their own")
        return shared_gateway()
    if "*" in shared or tenant in shared:
        return shared_gateway()
    return await _own(tenant)


async def _own(tenant: str) -> Gateway:
    now, known = time.monotonic(), _known.get(tenant)
    if known and now < known[0]:
        return known[2]
    try:
        gateway, ttl = await _ask(tenant)
    except _NoAnswer as e:
        if known and now - known[1] < KEEP_S:
            logger.warning(f"⚠️ [OPENCLAW_GATEWAY] {tenant}: {e}; the gateway known from before is used")
            return known[2]
        raise GatewayUnknown(f"the OpenClaw of tenant '{tenant}' could not be looked up: {e}") from None
    except GatewayUnknown:
        _known.pop(tenant, None)                    # a no is a no: what was known before must not outlive it
        raise
    if not (known and gateway.same_as(known[2])):
        logger.info(f"🛰️ [OPENCLAW_GATEWAY] {tenant}: {gateway.name} at {gateway.http_url}, token {fingerprint(gateway.token)}")
    _known[tenant] = (now + ttl, now, gateway)
    return gateway


async def _ask(tenant: str) -> Tuple[Gateway, float]:
    from guardianhub.agents.auth import agent_auth_headers
    from guardianhub.clients.registered_log_reader import _tool_registry_handout_url
    headers = agent_auth_headers()
    if not headers:
        raise GatewayUnknown(f"this service has no agent key, so it cannot ask for the OpenClaw of tenant '{tenant}'")
    try:
        async with httpx.AsyncClient(timeout=LOOKUP_TIMEOUT_S) as client:
            answer = await client.get(_tool_registry_handout_url(CAPABILITY), headers={"X-Tenant-ID": tenant, **headers})
        if answer.status_code >= 500:
            raise _NoAnswer(f"tool-registry answered HTTP {answer.status_code}")
        body = answer.json() if answer.status_code == 200 else {}
    except (httpx.HTTPError, ValueError) as e:
        raise _NoAnswer(f"tool-registry did not answer ({type(e).__name__})") from None
    if answer.status_code != 200:
        raise GatewayUnknown(f"tool-registry refused to say which OpenClaw tenant '{tenant}' has (HTTP {answer.status_code})")
    if not isinstance(body, Mapping) or body.get("granted") is not True:
        reason = str((body or {}).get("reason") or "not_assigned") if isinstance(body, Mapping) else "no usable answer"
        if reason == "vault_unavailable":
            raise _NoAnswer("Vault did not answer")
        raise GatewayUnknown(f"tenant '{tenant}' has no OpenClaw this agent may use ({reason})")
    gateway = await gateway_from(tenant, body)
    try:
        ttl = float(body.get("cache_ttl_seconds") or 60)
    except (TypeError, ValueError):
        ttl = 60.0
    return gateway, max(5.0, min(ttl, 600.0))


async def gateway_from(tenant: str, body: Mapping[str, Any]) -> Gateway:
    """A tenant's OpenClaw as its connection describes it: endpoint_url, settings, credentials, connection_name."""
    if str(body.get("tenant_id") or tenant) != tenant:
        raise GatewayUnknown(f"tool-registry answered for another tenant than '{tenant}'")
    keys = body.get("credentials") if isinstance(body.get("credentials"), Mapping) else {}
    missing = [name for name in (TOKEN, *DEVICE) if not keys.get(name)]
    if missing:
        raise GatewayUnknown(f"the OpenClaw of tenant '{tenant}' has no {', '.join(missing)} at its Vault path")
    options = body.get("settings") if isinstance(body.get("settings"), Mapping) else {}
    service = str(options.get("consul_service") or "").strip()
    url = await _from_consul(tenant, service) if service else _checked(tenant, str(body.get("endpoint_url") or ""))
    name = service or str(body.get("connection_name") or "its own")
    gateway = Gateway(name, url, (ws_from_http(url),), str(keys[TOKEN]), *(str(keys[n]) for n in DEVICE), tenant=tenant,
                      ca=str(options.get("ca_certificate") or "").strip() or None)
    try:
        gateway.ssl_context()
    except (ssl.SSLError, ValueError):
        raise GatewayUnknown(f"the certificate authority on the connection of tenant '{tenant}' cannot be read") from None
    return gateway


async def _from_consul(tenant: str, service: str) -> str:
    """The address of an OpenClaw we run. Consul only lists it while it is ready."""
    global _consul
    if _consul is None:
        from guardianhub.clients.consul_client import ConsulClient
        _consul = ConsulClient()
    try:
        found = await _consul.get_agent_instances(service)
    except Exception as e:
        raise _NoAnswer(f"Consul did not answer ({type(e).__name__})") from None
    if not found:                                   # Consul being away looks the same here
        raise _NoAnswer(f"Consul lists no ready '{service}' (an OpenClaw takes about 6 minutes to start)")
    for one in found:
        if CONSUL_TAG in one.tags and one.meta.get("tenant") == tenant:
            return one.base_url
    raise GatewayUnknown(f"'{service}' in Consul is not the OpenClaw of tenant '{tenant}' (tag '{CONSUL_TAG}', meta 'tenant')")


def _checked(tenant: str, url: str) -> str:
    """The address of an OpenClaw we do not run. Its token must not cross a network in the clear."""
    url = url.strip().rstrip("/")
    parts = urlsplit(url)
    host = parts.hostname or ""
    inside = host.endswith((".svc", ".svc.cluster.local"))
    if not host or parts.username or parts.query or not (parts.scheme == "https" or parts.scheme == "http" and inside):
        raise GatewayUnknown(f"the address of tenant '{tenant}'s OpenClaw must be https, or a Service in this cluster")
    return url
