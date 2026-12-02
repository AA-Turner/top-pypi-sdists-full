"""
Live agent directory: {Kubernetes Service name: base URL} for every agent in Consul.

Replaces the hand-written get_agent_service_map() dicts (Sutram, Ashtadhyayi). AgentDirectory IS a
dict, refreshed in place in the background, so callers that hold a reference and call .get(name)
keep working unchanged and always see the current mesh.

    directory = AgentDirectory.shared(fallback=static_map)   # seeded from the old static map
    url = directory.get("aiops-service")                   # http://aiops-service.yantram-agents.svc.cluster.local:4005
    url = directory.resolve("aiops")                       # also accepts the Consul name

Source: Consul catalog (agents tagged `agent`, synced from annotated Services; only Ready pods).
Resilience:
  - Consul unreachable or empty -> the last good map (initially the fallback) keeps serving
  - an agent missing from Consul (a pod restarting) stays for A2A_DIRECTORY_GRACE seconds (600)
  - refresh every A2A_DIRECTORY_REFRESH seconds (30); refresh_now() for an immediate update
"""
import asyncio
import os
import time
from typing import Dict, Optional

from guardianhub import get_logger

logger = get_logger(__name__)

REFRESH_SECONDS = float(os.getenv("A2A_DIRECTORY_REFRESH", "30"))
GRACE_SECONDS = float(os.getenv("A2A_DIRECTORY_GRACE", "600"))


class AgentDirectory(dict):
    _shared: Optional["AgentDirectory"] = None

    def __init__(self, fallback: Optional[Dict[str, Optional[str]]] = None, consul=None):
        super().__init__({k: v.rstrip("/") for k, v in (fallback or {}).items() if v})
        self._consul = consul
        self._last_seen: Dict[str, float] = {}
        self._task: Optional[asyncio.Task] = None
        self.source = "fallback"
        self.refreshed_at: Optional[float] = None

    @classmethod
    def shared(cls, fallback: Optional[Dict[str, Optional[str]]] = None) -> "AgentDirectory":
        """Process-wide directory; starts its background refresh when an event loop is running."""
        if cls._shared is None:
            cls._shared = cls(fallback)
        cls._shared.start()
        return cls._shared

    def _client(self):
        if self._consul is None:
            from guardianhub.clients.consul_client import ConsulClient
            self._consul = ConsulClient()
        return self._consul

    async def refresh_now(self) -> bool:
        """Pull the agent list from Consul; True when the map was updated from Consul."""
        try:
            agents = await self._client().list_agents(use_cache=False)
        except Exception as e:
            logger.warning(f"[DIRECTORY] Consul unreachable, keeping {self.source} map ({len(self)} agents): {e}")
            return False
        now = time.monotonic()
        fresh: Dict[str, str] = {}
        for a in agents:
            key = a.k8s_service or (a.name if a.name.endswith("-service") else f"{a.name}-service")
            fresh[key] = a.base_url
            self._last_seen[key] = now
        if not fresh:
            logger.warning(f"[DIRECTORY] Consul returned no agents, keeping {self.source} map ({len(self)} agents)")
            return False
        # Agents briefly missing (rolling restart) stay until their grace period ends
        for key, url in list(self.items()):
            if key not in fresh and now - self._last_seen.get(key, 0) < GRACE_SECONDS and self.source == "consul":
                fresh[key] = url
        added, removed = set(fresh) - set(self), set(self) - set(fresh)
        self.clear()
        self.update(fresh)
        self.source, self.refreshed_at = "consul", now
        if added or removed:
            logger.info(f"[DIRECTORY] {len(self)} agents from Consul (+{sorted(added)} -{sorted(removed)})")
        return True

    async def _loop(self) -> None:
        while True:
            await self.refresh_now()
            await asyncio.sleep(REFRESH_SECONDS)

    def start(self) -> None:
        if self._task and not self._task.done():
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return  # no loop yet: the next shared()/start() call from async code starts it
        self._task = loop.create_task(self._loop())

    def resolve(self, name: str) -> Optional[str]:
        """Base URL by Kubernetes Service name or Consul name ('aiops' or 'aiops-service')."""
        if not name or not isinstance(name, str):
            return None
        n = name.strip().lower()
        for key in (n, f"{n}-service", n[: -len("-service")] if n.endswith("-service") else None):
            if key and dict.__contains__(self, key):
                return dict.__getitem__(self, key)
        return None

    def get(self, key, default=None):
        """dict.get that also accepts the Consul name, so existing .get() callers need no change."""
        url = self.resolve(key) if isinstance(key, str) else dict.get(self, key)
        return url if url is not None else default
