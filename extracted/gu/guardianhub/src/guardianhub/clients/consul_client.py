# tool_registry_client.py
import json
import re
import time
from typing import Any, Dict, List, Optional, Literal, Tuple

import backoff
import httpx
from pydantic import BaseModel, Field
from guardianhub import get_logger

from guardianhub.config.settings import settings

logger = get_logger(__name__)


class ServiceCheck(BaseModel):
    """Model for Consul service check configuration."""
    CheckID: str
    Name: str
    HTTP: str
    Interval: str
    Timeout: str
    Status: str = "passing"


class ServiceRegistration(BaseModel):
    """Model for Consul service registration."""
    ID: str
    Name: str
    Address: str
    Port: int
    Tags: List[str] = Field(default_factory=list)
    Checks: List[ServiceCheck] = Field(default_factory=list)


class NodeDeregistration(BaseModel):
    """Model for Consul node deregistration."""
    Node: str
    ServiceID: Optional[str] = None
    CheckID: Optional[str] = None


class AgentEndpoint(BaseModel):
    """One agent instance as published in the Consul catalog by consul-k8s catalog sync.

    Kubernetes Services in yantram-agents opt in with consul.hashicorp.com/* annotations
    (service-sync, service-name, service-tags, service-meta-*); the meta keys land here.

    URLs use the agent's cluster DNS name, not the pod IP: agent MCP servers only accept
    their own DNS names as Host (guardianhub.mcp.serving), so an IP:port call gets 421.
    """
    name: str                               # Consul service name, e.g. "aiops"
    k8s_service: Optional[str] = None       # e.g. "aiops-service"
    namespace: Optional[str] = None         # e.g. "yantram-agents"
    address: str                            # pod IP (diagnostics / fallback only)
    port: int
    tags: List[str] = Field(default_factory=list)
    meta: Dict[str, str] = Field(default_factory=dict)

    @property
    def host(self) -> str:
        if self.k8s_service and self.namespace:
            return f"{self.k8s_service}.{self.namespace}.svc.cluster.local"
        return self.address

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def pod_url(self) -> str:
        return f"http://{self.address}:{self.port}"

    def _path(self, key: str, default: str) -> str:
        path = self.meta.get(key) or default
        return path if path.startswith("/") else f"/{path}"

    @property
    def mcp_url(self) -> str:
        return f"{self.base_url}{self._path('mcp-path', '/mcp/sse')}"

    @property
    def registry_url(self) -> str:
        return f"{self.base_url}{self._path('registry-path', '/api/v1/registry/annotated-tools')}"

    @property
    def health_url(self) -> str:
        return f"{self.base_url}{self._path('health-path', '/health')}"

    @property
    def brain(self) -> Optional[str]:
        return self.meta.get("brain")

    @property
    def domain(self) -> Optional[str]:
        return self.meta.get("domain")

    @property
    def capabilities(self) -> List[str]:
        return [c.strip() for c in self.meta.get("capabilities", "").split(",") if c.strip()]


class ConsulClient:
    """HTTP client for Consul service discovery and health monitoring."""

    def __init__(self, base_url: Optional[str] = None, timeout: int = 10):
        self._base_url = base_url or settings.endpoints.CONSUL_HTTP_ADDR
        self._timeout = timeout
        # Agent endpoints are pod IPs from catalog sync; cache briefly so a restarted pod is
        # picked up within AGENT_CACHE_TTL seconds without hitting Consul on every call.
        self._agent_cache: Dict[str, Tuple[float, List[AgentEndpoint]]] = {}

    async def _request(
            self,
            method: str,
            path: str,
            json_data: Optional[Dict] = None,
            params: Optional[Dict] = None
    ) -> Any:
        """Base request method with retry logic."""
        url = f"{self._base_url.rstrip('/')}{path}"
        headers = {"Content-Type": "application/json"}

        @backoff.on_exception(
            backoff.expo,
            (httpx.RequestError, httpx.HTTPStatusError),
            max_tries=3
        )
        async def _make_request():
            async with httpx.AsyncClient(timeout=self._timeout) as client:
                response = await client.request(
                    method,
                    url,
                    json=json_data,
                    params=params,
                    headers=headers
                )
                response.raise_for_status()
                if response.status_code == 204:  # No Content
                    return None
                return response.json() if response.content else None

        return await _make_request()

    async def get_service_url(self, service_name: str) -> str:
        """
        High-level discovery: Returns a usable base URL for a healthy service instance.
        If multiple instances exist, it returns the first healthy one.
        """
        health_data = await self.get_service_health(service_name, passing_only=True)

        if not health_data:
            raise RuntimeError(f"No healthy instances of service '{service_name}' found in Consul.")

        # Consul health/service response structure:
        # health_data[0]['Service']['Address'] and health_data[0]['Service']['Port']
        instance = health_data[0].get("Service", {})
        address = instance.get("Address") or health_data[0].get("Node", {}).get("Address")
        port = instance.get("Port")

        if not address or not port:
            raise ValueError(f"Could not resolve Address/Port for service: {service_name}")

        return f"http://{address}:{port}"

    async def register_service(self, service: ServiceRegistration) -> bool:
        """Register a new service with Consul."""
        path = f"/v1/agent/service/register"
        data = service.dict(exclude_none=True)
        try:
            await self._request("PUT", path, json_data=data)
            logger.info(f"Successfully registered service: {service.ID}")
            return True
        except Exception as e:
            logger.error(f"Failed to register service {service.ID}: {str(e)}")
            return False

    async def deregister_service(self, service_id: str) -> bool:
        """Deregister a service from Consul."""
        path = f"/v1/agent/service/deregister/{service_id}"
        try:
            await self._request("PUT", path)
            logger.info(f"Successfully deregistered service: {service_id}")
            return True
        except Exception as e:
            logger.error(f"Failed to deregister service {service_id}: {str(e)}")
            return False

    async def deregister_node(self, node: NodeDeregistration) -> bool:
        """Deregister a node and/or its services from Consul catalog."""
        path = "/v1/catalog/deregister"
        try:
            await self._request("PUT", path, json_data=node.dict(exclude_none=True))
            logger.info(f"Successfully deregistered node: {node.Node}")
            return True
        except Exception as e:
            logger.error(f"Failed to deregister node {node.Node}: {str(e)}")
            return False

    async def get_service_health(
            self,
            service_name: str,
            passing_only: bool = True
    ) -> List[Dict[str, Any]]:
        """Get health status of a service."""
        path = f"/v1/health/service/{service_name}"
        params = {"passing": "1"} if passing_only else {}
        try:
            return await self._request("GET", path, params=params)
        except Exception as e:
            logger.error(f"Failed to get health for service {service_name}: {str(e)}")
            return []

    async def get_services_by_health_state(
            self,
            state: Literal["passing", "warning", "critical"]
    ) -> List[Dict[str, Any]]:
        """Get services by their health state."""
        path = f"/v1/health/state/{state}"
        try:
            return await self._request("GET", path)
        except Exception as e:
            logger.error(f"Failed to get services with state {state}: {str(e)}")
            return []

    async def fire_event(self, name: str, payload: Optional[Dict] = None) -> bool:
        """Fire a new Consul event."""
        path = f"/v1/event/fire/{name}"
        try:
            result = await self._request("PUT", path, json_data=payload or {})
            logger.info(f"Fired event {name} with ID: {result.get('ID')}")
            return True
        except Exception as e:
            logger.error(f"Failed to fire event {name}: {str(e)}")
            return False

    async def list_services(self) -> Dict[str, Any]:
        """List all registered services in Consul."""
        try:
            return await self._request("GET", "/v1/agent/services")
        except Exception as e:
            logger.error(f"Failed to list services: {str(e)}")
            return {}

    # ------------------------------------------------------------------ #
    # Agent mesh: the catalog view used by A2AClient, Sutram and OpenClaw
    # ------------------------------------------------------------------ #
    AGENT_TAG = "agent"
    AGENT_CACHE_TTL = 15.0

    async def list_catalog_services(self, tag: Optional[str] = None) -> Dict[str, List[str]]:
        """All service names in the Consul catalog -> tags (optionally only those with `tag`).

        Unlike list_services() (the local agent's view), this sees services registered by
        catalog sync on the k8s-sync node.
        """
        try:
            services = await self._request("GET", "/v1/catalog/services") or {}
        except Exception as e:
            logger.error(f"Failed to list catalog services: {e}")
            return {}
        if tag:
            services = {name: tags for name, tags in services.items() if tag in (tags or [])}
        return services

    DEFAULT_AGENT_NAMESPACE = "yantram-agents"

    @classmethod
    def _to_agent_endpoint(cls, entry: Dict[str, Any]) -> Optional[AgentEndpoint]:
        svc = entry.get("Service", {}) or {}
        address = svc.get("Address") or (entry.get("Node", {}) or {}).get("Address")
        port = svc.get("Port")
        name = svc.get("Service", "")
        if not address or not port or not name:
            return None
        meta = svc.get("Meta", {}) or {}
        tags = svc.get("Tags", []) or []
        # Namespace: catalog sync writes external-k8s-ns. Service name: explicit meta, else the
        # <name>-service convention every agent Service follows (aiops -> aiops-service).
        namespace = meta.get("external-k8s-ns") or meta.get("k8s-namespace") or (
            cls.DEFAULT_AGENT_NAMESPACE if cls.DEFAULT_AGENT_NAMESPACE in tags else None)
        k8s_service = meta.get("k8s-service") or meta.get("k8s-service-name")
        if not k8s_service and meta.get("external-k8s-ref-kind") == "service":
            k8s_service = meta.get("external-k8s-ref-name")
        if not k8s_service and namespace:
            k8s_service = name if name.endswith("-service") else f"{name}-service"
        return AgentEndpoint(
            name=name, k8s_service=k8s_service, namespace=namespace,
            address=address, port=int(port), tags=tags, meta=meta,
        )

    async def get_agent_instances(self, service_name: str, use_cache: bool = True) -> List[AgentEndpoint]:
        """Healthy instances of one agent service (only Ready pods are synced)."""
        now = time.monotonic()
        cached = self._agent_cache.get(service_name)
        if use_cache and cached and now - cached[0] < self.AGENT_CACHE_TTL:
            return cached[1]
        entries = await self.get_service_health(service_name, passing_only=True) or []
        instances = [a for a in (self._to_agent_endpoint(e) for e in entries) if a]
        self._agent_cache[service_name] = (now, instances)
        return instances

    async def list_agents(self, use_cache: bool = True) -> List[AgentEndpoint]:
        """One healthy instance per agent service tagged `agent`."""
        agents: List[AgentEndpoint] = []
        for name in sorted(await self.list_catalog_services(tag=self.AGENT_TAG)):
            instances = await self.get_agent_instances(name, use_cache=use_cache)
            if instances:
                agents.append(instances[0])
            else:
                logger.warning(f"[MESH] Agent '{name}' is in the catalog but has no healthy instance")
        return agents

    @staticmethod
    def _candidate_names(agent: str) -> List[str]:
        """'data-principal-service' and 'data-principal' both resolve to Consul 'data-principal'."""
        name = agent.strip().lower()
        names = [name]
        if name.endswith("-service"):
            names.append(name[: -len("-service")])
        return names

    async def get_agent(self, agent: str) -> Optional[AgentEndpoint]:
        """Resolve an agent by Consul name or Kubernetes Service name."""
        for candidate in self._candidate_names(agent):
            instances = await self.get_agent_instances(candidate)
            if instances:
                return instances[0]
        # Last resort: match on the synced k8s-service-name meta (Consul name set differently).
        for a in await self.list_agents():
            if a.k8s_service and a.k8s_service.lower() == agent.strip().lower():
                return a
        return None

    async def resolve_agent_endpoint(self, agent: str) -> Optional[str]:
        """Base URL (http://<svc>.<ns>.svc.cluster.local:<port>) of a healthy agent, or None."""
        found = await self.get_agent(agent)
        if not found:
            logger.warning(f"[MESH] Could not resolve agent '{agent}' in Consul")
            return None
        return found.base_url

    async def resolve_agent_mcp_url(self, agent: str) -> Optional[str]:
        """MCP SSE URL of a healthy instance (meta mcp-path, default /mcp/sse), or None."""
        found = await self.get_agent(agent)
        return found.mcp_url if found else None

    async def find_agents_by_intent(self, intent: str) -> List[str]:
        """Consul names of agents whose capabilities / domain / brain / name match the intent.

        Matching is token based: "pii scan" matches capability "pii-scan"; "kubernetes"
        matches aiops. Agents are ranked by how many intent tokens they match.
        """
        tokens = [t for t in re.split(r"[^a-z0-9]+", (intent or "").lower()) if len(t) > 1]
        if not tokens:
            return []
        scored: List[Tuple[int, str]] = []
        for a in await self.list_agents():
            haystack = " ".join(
                [a.name, a.brain or "", a.domain or "", " ".join(a.capabilities)]
            ).lower()
            words = set(re.split(r"[^a-z0-9]+", haystack))
            score = sum(1 for t in tokens if t in words)
            if score:
                scored.append((score, a.name))
        return [name for _, name in sorted(scored, key=lambda s: (-s[0], s[1]))]
