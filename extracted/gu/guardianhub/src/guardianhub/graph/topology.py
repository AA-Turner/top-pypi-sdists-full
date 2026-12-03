"""
A workload's place in the dependency graph, read through Ashtadhyayi (/api/v1/grammar/graph/context and
/blast-radius), which owns the entity graph: configuration refreshed every 15 minutes from Kubernetes, failing calls
harvested from logs by Akshi.

    Topology.from_context(ctx)   typed view of the context pack: dependencies failing now (logs), failed in the last
                                 day, with no ready endpoints; callers failing on it; dependents (2 hops)
    Topology.neighbours()        {node: how it stands to the target} for the ones that matter to a fault
    TopologyClient               the HTTP calls, cached per target, tenant header, never raises

One implementation for the aiops investigation (prompt context, related lessons, the reuse guard) and Sutram (the
verdict, run facts, Narasimha's plan notes, re-run suggestions); they each had their own until 2 Dec 2026.
"""
from __future__ import annotations

import os
import re
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
from pydantic import BaseModel, Field

from guardianhub.logging import get_logger

logger = get_logger(__name__)

TIMEOUT_S = float(os.getenv("GRAPH_TOPOLOGY_TIMEOUT_S", "6"))
CACHE_S = float(os.getenv("GRAPH_TOPOLOGY_CACHE_S", "60"))
DEFAULT_URL = "http://ashtadhyayi-service.yantram-core.svc.cluster.local:4000"
_POD_SUFFIX = re.compile(r"-[a-z0-9]{8,10}-[a-z0-9]{5}$")


def short(node: Any) -> str:
    """'yantram-mind/litellm-proxy' -> 'litellm-proxy'; 'yantram-core/sutram-ai-host-service' -> 'sutram-ai-host';
    'yantram-obs/deployment:langfuse-worker' -> 'langfuse-worker'."""
    name = str(node or "").split("/", 1)[-1].split(":", 1)[-1].lower()
    return name[:-len("-service")] if name.endswith("-service") else name


class Topology(BaseModel):
    node: str
    failing_now: List[str] = Field(default_factory=list)      # dependencies the target is failing on now (logs)
    failing_before: List[str] = Field(default_factory=list)   # failing in the last day, not now
    down: List[str] = Field(default_factory=list)             # no ready endpoints, or no workload behind them
    failing_callers: List[str] = Field(default_factory=list)  # others failing on the target
    dependents: List[Dict[str, Any]] = Field(default_factory=list)   # [{node, hops}]: what calls the target
    dependencies: int = 0
    last_failure: Dict[str, str] = Field(default_factory=dict)       # dependency -> last failure (ISO)

    @classmethod
    def from_context(cls, ctx: Any) -> Optional["Topology"]:
        if not isinstance(ctx, dict) or ctx.get("source") != "neo4j":
            return None
        calls = ctx.get("calls") or []
        observed = [c for c in calls if c.get("evidence") == "observed" and c.get("node")]
        return cls(
            node=str((ctx.get("entity") or {}).get("node") or "?"),
            failing_now=[c["node"] for c in observed if c.get("failing_now")],
            failing_before=[c["node"] for c in observed if not c.get("failing_now")],
            down=[c["node"] for c in calls if c.get("node") and c.get("kind") != "external"
                  and (c.get("orphan") or c.get("ready_endpoints") == 0)],
            failing_callers=[str(f.get("node")) for f in ctx.get("failing_callers") or [] if f.get("node")],
            dependents=[{"node": d.get("node"), "hops": d.get("hops")} for d in ctx.get("called_by") or []
                        if d.get("node")],
            dependencies=len(calls),
            last_failure={c["node"]: str(c["last_failure"]) for c in observed if c.get("last_failure")})

    @property
    def still_failing(self) -> bool:
        """The target is failing calls right now (from logs): not a fault that has cleared."""
        return bool(self.failing_now)

    def neighbours(self, limit: int = 6) -> Dict[str, str]:
        """The neighbours that matter for a fault, most telling first: {node: how it stands to the target}."""
        out: Dict[str, str] = {}
        for n in self.failing_now:
            out.setdefault(n, "a dependency seen failing now")
        for n in self.failing_before:
            out.setdefault(n, f"a dependency seen failing (last {self.last_failure.get(n, '?')[:16]})")
        for n in self.down:
            out.setdefault(n, "a dependency with no ready endpoints")
        for n in self.failing_callers:
            out.setdefault(n, "a caller failing on it")
        return dict(list(out.items())[:limit])

    @staticmethod
    def names(nodes: List[str], limit: int = 6) -> str:
        return ", ".join(nodes[:limit]) + (f" and {len(nodes) - limit} more" if len(nodes) > limit else "")

    def blast_radius(self) -> str:
        direct = [d["node"] for d in self.dependents if d.get("hops") == 1]
        return (f"{len(self.dependents)} dependent(s)" + (f", {len(direct)} direct: {self.names(direct)}" if direct
                                                         else f": {self.names([d['node'] for d in self.dependents])}"))

    def lines(self) -> List[str]:
        out = [f"Dependency graph for {self.node} (live: configuration every 15 min, failures from logs): "
               f"{self.dependencies} dependencies, {self.blast_radius() if self.dependents else 'nothing depends on it'}"]
        if self.failing_now:
            out.append(f"  Failing on NOW: {self.names(self.failing_now)}")
        if self.failing_before:
            out.append(f"  Failed on in the last day (not now): {self.names(self.failing_before)}")
        if self.down:
            out.append(f"  Dependencies with no ready endpoints: {self.names(self.down)}")
        if self.failing_callers:
            out.append(f"  Callers failing on it: {self.names(self.failing_callers)}")
        return out

    def summary(self) -> Dict[str, Any]:
        return self.model_dump(exclude_defaults=True, exclude={"last_failure"})


def target_of(plan_steps: Any) -> Tuple[Optional[str], Optional[str]]:
    """(namespace, workload) a plan works on: the investigate step's target, else any step naming both. A pod name is
    trimmed to its workload; a guessed target is no target."""
    steps = [s for s in plan_steps or [] if isinstance(s, dict)]
    steps.sort(key=lambda s: "investigate" not in str(s.get("tool_name")))
    for s in steps:
        a = s.get("tool_args") or s.get("action_input") or {}
        if not isinstance(a, dict) or a.get("target_guessed"):
            continue
        ns = a.get("target_ci") or a.get("namespace")
        wl = a.get("workload") or _POD_SUFFIX.sub("", str(a.get("source_ci") or a.get("pod") or ""))
        if ns and wl and isinstance(ns, str):
            return ns, wl
    return None, None


def _base_url() -> str:
    url = os.getenv("ASHTADHYAYI_SERVICE_URL")
    if not url:
        try:
            from guardianhub.config.settings import settings
            url = settings.endpoints.get("ASHTADHYAYI_SERVICE_URL")
        except Exception:
            url = None
    return (url or DEFAULT_URL).rstrip("/")


class TopologyClient:
    """Reads the dependency graph. Every call is best effort: {} / None when the graph has nothing or is unreachable,
    and results are cached CACHE_S per (tenant, target), because one run asks several times."""

    _cache: Dict[Tuple[str, ...], Tuple[float, Any]] = {}

    def __init__(self, base_url: Optional[str] = None, timeout: float = TIMEOUT_S, cache_s: float = CACHE_S):
        self.base_url, self.timeout, self.cache_s = (base_url or _base_url()).rstrip("/"), timeout, cache_s

    async def _get(self, path: str, params: Dict[str, Any], tenant: Optional[str]) -> Dict[str, Any]:
        key = (path, str(tenant or ""), *(f"{k}={v}" for k, v in sorted(params.items())))
        hit = self._cache.get(key)
        if hit and time.monotonic() - hit[0] < self.cache_s:
            return hit[1]
        out: Dict[str, Any] = {}
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                r = await client.get(f"{self.base_url}/api/v1/grammar/graph/{path}", params=params,
                                     headers={"X-Tenant-ID": tenant} if tenant else {})
                r.raise_for_status()
                body = r.json()
                out = body if isinstance(body, dict) else {}
        except Exception as e:
            logger.warning(f"⚠️ [GRAPH] {path} {params}: not read ({type(e).__name__}: {e})")
        self._cache[key] = (time.monotonic(), out)
        return out

    async def context(self, namespace: Optional[str], workload: Optional[str],
                      tenant: Optional[str] = None) -> Dict[str, Any]:
        """The raw context pack for a workload ({} without one): what it calls, with evidence and state, and what
        calls it. For prompt text that needs every field; Topology.from_context for the typed view."""
        if not namespace or not workload:
            return {}
        ctx = await self._get("context", {"namespace": namespace, "workload": workload}, tenant)
        return ctx if ctx.get("source") == "neo4j" else {}

    async def topology(self, namespace: Optional[str], workload: Optional[str],
                       tenant: Optional[str] = None) -> Optional[Topology]:
        return Topology.from_context(await self.context(namespace, workload, tenant))

    async def for_plan(self, plan_steps: Any, tenant: Optional[str] = None) -> Optional[Topology]:
        return await self.topology(*target_of(plan_steps), tenant=tenant)

    async def blast_radius(self, node: str, depth: int = 2, tenant: Optional[str] = None) -> List[Dict[str, Any]]:
        """Everything that depends on `node` up to `depth` hops: [{node, hops}] ([] when unknown)."""
        if not node:
            return []
        body = await self._get("blast-radius", {"node": node, "depth": max(1, min(int(depth), 5))}, tenant)
        return list(body.get("dependents") or [])

    @classmethod
    def clear_cache(cls) -> None:
        cls._cache.clear()
