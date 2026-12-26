"""
Agent-to-agent (A2A) collaboration over the MCP mesh.

Discovery is Consul (catalog sync of annotated agent Services, see ConsulClient.list_agents);
execution is the target agent's own MCP tools at its mcp-path (/mcp/sse). There is no separate
A2A inbox: an agent asking a peer for help is an MCP tool call, so it runs the same tool code,
the same muscle activity and the same governance tier as OpenClaw or a Sutram mission step.

    a2a = A2AClient(sender_name="aiops", consul_service=ConsulClient())
    await a2a.discover("pii scan")                        # -> ["db-compliance", "data-principal"]
    await a2a.list_tools("db-compliance")                 # -> {tool: governance_tier}
    await a2a.call_tool("db-compliance", "run_relational_db_recon", {"database_url": ...})
    await a2a.recruit_ranger(specialty="pii scan", objective="scan orders db", context={...})

    # Web work in one line (recruits the agent that advertises the capability, e.g. research-service)
    await a2a.research("How do Temporal activity heartbeats work?")      # {answer, confidence, sources, gaps}
    await a2a.web_search("crawl4ai shared browser")                       # {results: [{url, title, snippet}]}
    await a2a.fetch_page("https://docs.temporal.io/activities")           # {markdown, ...}
    await a2a.extract_page(url, schema={...}, instructions="...")         # {data: {...matching schema}}

Governance: tools tagged GOVERNED_HUMAN_APPROVAL are never executed peer-to-peer; the call
returns status REQUIRES_APPROVAL so the caller routes it through its approval gate.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

import httpx

from guardianhub import get_logger

logger = get_logger(__name__)

HUMAN_GATED = "GOVERNED_HUMAN_APPROVAL"
READ_ONLY = "RULE_GOVERNED_PRIMITIVE"

# ---------------------------------------------------------------- hardening knobs
MAX_ARG_BYTES = int(os.getenv("A2A_MAX_ARG_BYTES", str(256 * 1024)))
MAX_RESULT_BYTES = int(os.getenv("A2A_MAX_RESULT_BYTES", str(1024 * 1024)))
REGISTRY_TTL = float(os.getenv("A2A_REGISTRY_TTL", "60"))
BREAKER_THRESHOLD = int(os.getenv("A2A_BREAKER_THRESHOLD", "3"))
BREAKER_COOLDOWN = float(os.getenv("A2A_BREAKER_COOLDOWN", "60"))
CONNECT_TIMEOUT = float(os.getenv("A2A_CONNECT_TIMEOUT", "10"))

# Failure classes reported in an outcome's error_class
UNREACHABLE, TIMEOUT, REJECTED, GOVERNANCE, LOOP, TOO_LARGE, CIRCUIT_OPEN = (
    "unreachable", "timeout", "rejected", "governance", "loop", "too_large", "circuit_open")


class _ToolError(Exception):
    """The peer ran the tool and reported an error: the peer is healthy, the call is not retried."""


class _ConnectPhaseError(Exception):
    """Failed before the tool was invoked (connect / initialize): always safe to retry."""


class _Breaker:
    """Per-peer circuit breaker: BREAKER_THRESHOLD transport failures in a row open it for BREAKER_COOLDOWN s."""

    def __init__(self):
        self.failures = 0
        self.open_until = 0.0

    def is_open(self) -> bool:
        return time.monotonic() < self.open_until

    def success(self) -> None:
        self.failures, self.open_until = 0, 0.0

    def failure(self) -> None:
        self.failures += 1
        if self.failures >= BREAKER_THRESHOLD:
            self.open_until = time.monotonic() + BREAKER_COOLDOWN
            self.failures = 0


_BREAKERS: Dict[str, _Breaker] = {}
_REGISTRY_CACHE: Dict[str, Tuple[float, Dict[str, str]]] = {}


def _breaker(agent: str) -> _Breaker:
    return _BREAKERS.setdefault(agent, _Breaker())


def _is_transient(e: BaseException) -> bool:
    if isinstance(e, (_ConnectPhaseError, asyncio.TimeoutError, TimeoutError, ConnectionError, OSError)):
        return True
    name = type(e).__name__
    text = str(e)
    return (name in ("ConnectError", "ConnectTimeout", "ReadTimeout", "RemoteProtocolError", "ReadError",
                     "ClosedResourceError", "EndOfStream", "BrokenResourceError")
            or any(code in text for code in (" 502", " 503", " 504", "502 ", "503 ", "504 ")))


def _traceparent() -> Optional[str]:
    try:
        from opentelemetry import trace
        ctx = trace.get_current_span().get_span_context()
        if ctx and ctx.is_valid:
            return f"00-{ctx.trace_id:032x}-{ctx.span_id:016x}-{int(ctx.trace_flags):02x}"
    except Exception:
        pass
    return None


def _tokens(text: str) -> List[str]:
    return [t for t in re.split(r"[^a-z0-9]+", (text or "").lower()) if len(t) > 1]


def _decode_tool_result(result: Any) -> Any:
    """CallToolResult -> structured content, else JSON-decoded text, else the text.

    mcp 2.x names the fields structured_content / is_error (1.x: structuredContent / isError).
    """
    structured = getattr(result, "structured_content", None)
    if structured is None:
        structured = getattr(result, "structuredContent", None)
    if structured:
        return structured.get("result", structured) if isinstance(structured, dict) else structured
    texts = [getattr(c, "text", None) for c in (getattr(result, "content", None) or [])]
    texts = [t for t in texts if t is not None]
    if not texts:
        return None
    joined = texts[0] if len(texts) == 1 else "\n".join(texts)
    try:
        return json.loads(joined)
    except (TypeError, ValueError):
        return joined


class A2AClient:
    """Peer discovery (Consul) + peer execution (the peer's MCP tools)."""

    def __init__(self, sender_name: str, consul_service: Any, timeout: float = 120.0):
        self.sender_name = sender_name
        self.consul = consul_service
        self.timeout = timeout

    # ---------------------------------------------------------------- discovery
    def _is_self(self, agent_name: str) -> bool:
        me = (self.sender_name or "").lower()
        names = {me, me[: -len("-service")] if me.endswith("-service") else f"{me}-service"}
        return agent_name.lower() in names

    async def discover(self, intent: str) -> List[str]:
        """Peers (never this agent) whose capabilities / domain / brain match the intent, best first."""
        return [a for a in await self.consul.find_agents_by_intent(intent) if not self._is_self(a)]

    async def broadcast_capability_request(self, intent: str) -> List[str]:
        """Back-compat name for discover()."""
        return await self.discover(intent)

    async def list_tools(self, agent: str, use_cache: bool = True) -> Dict[str, str]:
        """{tool_name: governance_tier} from the peer's annotated-tools registry route (cached REGISTRY_TTL s)."""
        target = await self.consul.get_agent(agent)
        if not target:
            raise LookupError(f"Agent '{agent}' not found in Consul")
        cached = _REGISTRY_CACHE.get(target.name)
        if use_cache and cached and time.monotonic() - cached[0] < REGISTRY_TTL:
            return cached[1]
        async with httpx.AsyncClient(timeout=CONNECT_TIMEOUT * 2) as client:
            resp = await client.get(target.registry_url)
            resp.raise_for_status()
            body = resp.json()
        tiers: Dict[str, str] = {}
        for entry in (body.get("action_registry") or {}).values():
            tool = entry.get("bound_tool")
            if tool and tool not in tiers:
                tiers[tool] = entry.get("governance_tier") or READ_ONLY
        for tool in body.get("tools") or []:
            tiers.setdefault(tool, READ_ONLY)
        _REGISTRY_CACHE[target.name] = (time.monotonic(), tiers)
        return tiers

    # ---------------------------------------------------------------- execution
    def _outbound_headers(self, session_id: Optional[str] = None) -> Dict[str, str]:
        from guardianhub.mcp.a2a_context import (CALLER_HEADER, HOP_HEADER, INBOUND_HOP, INBOUND_SESSION,
                                                  SESSION_HEADER, TENANT_HEADER)
        from guardianhub.tenancy import current_tenant
        headers = {HOP_HEADER: str(INBOUND_HOP.get() + 1), CALLER_HEADER: str(self.sender_name)}
        session = session_id or INBOUND_SESSION.get()
        if session:
            headers[SESSION_HEADER] = str(session)
        tenant = current_tenant()
        if tenant:
            headers[TENANT_HEADER] = tenant
        tp = _traceparent()
        if tp:
            headers["traceparent"] = tp
        return headers

    async def _mcp_call(self, mcp_url: str, tool: str, arguments: Dict[str, Any],
                        headers: Optional[Dict[str, str]] = None) -> Any:
        try:
            from mcp import ClientSession
            from mcp.client.sse import sse_client
        except ImportError as e:  # guardianhub[mcp] not installed
            raise RuntimeError("A2A needs the MCP client: install guardianhub[mcp]") from e
        phase = "connect"
        try:
            async with sse_client(mcp_url, headers=headers or {}, timeout=CONNECT_TIMEOUT,
                                  sse_read_timeout=self.timeout) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    phase = "call"
                    result = await session.call_tool(tool, arguments)
        except BaseException as e:
            if isinstance(e, (asyncio.CancelledError, KeyboardInterrupt)):
                raise
            if phase == "connect":
                raise _ConnectPhaseError(f"{type(e).__name__}: {e}") from e
            raise
        if getattr(result, "result_type", "complete") != "complete":
            # mcp 2.x InputRequiredResult: the peer tool asked for interactive input.
            raise _ToolError(f"{tool} asked for interactive input ({type(result).__name__}); "
                             "A2A calls must pass every argument up front")
        if getattr(result, "is_error", False) or getattr(result, "isError", False):
            raise _ToolError(f"{tool} failed: {_decode_tool_result(result)}")
        return _decode_tool_result(result)

    async def call_tool(
        self,
        agent: str,
        tool: str,
        arguments: Optional[Dict[str, Any]] = None,
        governance_tier: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Run one MCP tool on a peer. Fails closed and never raises:
        - unknown governance tier (registry unreachable) -> refused, error_class governance
        - GOVERNED_HUMAN_APPROVAL -> REQUIRES_APPROVAL, not executed
        - hop above A2A_MAX_HOPS -> refused before connecting, error_class loop
        - arguments above A2A_MAX_ARG_BYTES -> refused, error_class too_large
        - peer's breaker open -> skipped, error_class circuit_open
        - transport failures retried with backoff: always when the tool was never invoked, and up to
          2 attempts in total for READ_ONLY tools; a tool that reported an error is never retried
        Outcome: {status, agent_name, tool, mcp_url, governance_tier, attempts, duration_ms,
                  result | error + error_class, truncated?}
        """
        from guardianhub.mcp.a2a_context import INBOUND_HOP, max_hops
        started = time.monotonic()
        arguments = arguments or {}

        def done(status: str, **extra) -> Dict[str, Any]:
            return {"agent_name": agent, "tool": tool, "status": status,
                    "duration_ms": int((time.monotonic() - started) * 1000), **extra}

        target = await self.consul.get_agent(agent)
        if not target:
            return done("FAILED", error=f"Agent '{agent}' not found in Consul", error_class=UNREACHABLE)
        agent = target.name
        base = {"mcp_url": target.mcp_url}
        breaker = _breaker(agent)
        if breaker.is_open():
            return done("FAILED", **base, error=f"{agent} is failing; skipped for now", error_class=CIRCUIT_OPEN)
        if INBOUND_HOP.get() + 1 > max_hops():
            return done("FAILED", **base, error=f"A2A hop limit reached ({max_hops()})", error_class=LOOP)
        if governance_tier is None:
            try:
                governance_tier = (await self.list_tools(agent)).get(tool)
            except Exception as e:
                logger.warning(f"[A2A] {agent} tool registry unreachable: {e}")
                breaker.failure()
                return done("FAILED", **base, error=f"governance tier of {agent}.{tool} unknown ({e}); refusing",
                            error_class=GOVERNANCE)
            if governance_tier is None:
                return done("FAILED", **base, error=f"{agent} does not expose tool '{tool}'", error_class=REJECTED)
        base["governance_tier"] = governance_tier
        if governance_tier == HUMAN_GATED:
            logger.info(f"[A2A] {self.sender_name} -> {agent}.{tool} needs human approval")
            return done("REQUIRES_APPROVAL", **base, arguments=arguments)
        try:
            size = len(json.dumps(arguments, default=str).encode())
        except (TypeError, ValueError) as e:
            return done("FAILED", **base, error=f"arguments are not JSON serialisable: {e}", error_class=REJECTED)
        if size > MAX_ARG_BYTES:
            return done("FAILED", **base, error=f"arguments {size} B > {MAX_ARG_BYTES} B", error_class=TOO_LARGE)

        headers = self._outbound_headers(session_id)
        attempt, last_error, last_class = 0, None, UNREACHABLE
        while True:
            attempt += 1
            logger.info(f"[A2A] {self.sender_name} -> {agent}.{tool} (attempt {attempt}, hop {headers.get('x-a2a-hop')})")
            try:
                result = await asyncio.wait_for(self._mcp_call(target.mcp_url, tool, arguments, headers),
                                                timeout=self.timeout + CONNECT_TIMEOUT)
                breaker.success()
                out = done("COMPLETED", **base, attempts=attempt, result=result)
                encoded = json.dumps(result, default=str)
                if len(encoded.encode()) > MAX_RESULT_BYTES:
                    out["result"] = {"preview": encoded[:4000], "size_bytes": len(encoded.encode())}
                    out["truncated"] = True
                return out
            except _ToolError as e:
                breaker.success()  # the peer answered: it is healthy, the request was the problem
                return done("FAILED", **base, attempts=attempt, error=str(e), error_class=REJECTED)
            except Exception as e:
                last_error = f"{type(e).__name__}: {e}"
                last_class = TIMEOUT if isinstance(e, (asyncio.TimeoutError, TimeoutError)) else UNREACHABLE
                if not _is_transient(e):
                    return done("FAILED", **base, attempts=attempt, error=last_error, error_class=REJECTED)
                breaker.failure()
                safe = isinstance(e, _ConnectPhaseError) or governance_tier == READ_ONLY
                if not safe or attempt >= 2 or breaker.is_open():
                    logger.error(f"[A2A] {agent}.{tool} failed after {attempt} attempt(s): {last_error}")
                    return done("FAILED", **base, attempts=attempt, error=last_error, error_class=last_class)
                await asyncio.sleep(0.5 * attempt)

    @staticmethod
    def _pick_tool(tiers: Dict[str, str], objective: str) -> Optional[str]:
        """Best tool name match for the objective; human-gated tools are never auto-picked."""
        wanted = set(_tokens(objective))
        best, best_score = None, 0
        for tool, tier in sorted(tiers.items()):
            if tier == HUMAN_GATED:
                continue
            score = len(wanted & set(_tokens(tool)))
            if score > best_score:
                best, best_score = tool, score
        return best

    async def recruit_ranger(
        self,
        specialty: str,
        objective: str,
        priority: str = "NORMAL",
        context: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        Find a peer for `specialty` and run one of its tools for `objective`.

        context keys (all optional): "agent" (skip discovery), "tool" (skip tool matching),
        "tool_args" (tool arguments), "session_id", "dry_run" (resolve the peer and tool, call nothing).
        Returns {status, agent_name, mission_id, metadata} - the shape
        SpecialistBase.recruit_specialist_support turns into PeerSupportOutcome.
        """
        context = dict(context or {})
        mission_id = context.get("session_id") or f"a2a-{uuid.uuid4().hex[:12]}"
        # A named tool (e.g. the helpers' `consult`) means "find agents with this specialty": match on
        # the specialty alone so words in the objective don't rank unrelated agents first.
        intent = specialty if context.get("tool") else f"{specialty} {objective}"
        candidates = [context["agent"]] if context.get("agent") else await self.discover(intent)
        if not candidates:
            return {"status": "REJECTED", "agent_name": "None", "mission_id": mission_id,
                    "metadata": {"reason": f"No peer agent matches '{specialty}'"}}

        failures: List[Dict[str, Any]] = []
        for agent in candidates:
            if _breaker(agent).is_open():
                failures.append({"agent": agent, "error_class": CIRCUIT_OPEN})
                continue
            try:
                tiers = await self.list_tools(agent)
            except Exception as e:
                logger.warning(f"[A2A] Skipping {agent}: {e}")
                failures.append({"agent": agent, "error_class": GOVERNANCE, "error": str(e)})
                continue
            tool = context.get("tool") or self._pick_tool(tiers, objective)
            if not tool or tool not in tiers:
                logger.info(f"[A2A] {agent} has no tool for '{objective}'")
                continue
            if context.get("dry_run"):  # test missions: prove discovery + governance, call nothing
                return {"status": "DRY_RUN", "agent_name": agent, "mission_id": mission_id,
                        "metadata": {"tool": tool, "governance_tier": tiers.get(tool), "candidates": candidates}}
            outcome = await self.call_tool(agent, tool, context.get("tool_args") or {}, tiers.get(tool),
                                           session_id=context.get("session_id"))
            if outcome["status"] == "FAILED" and outcome.get("error_class") in (UNREACHABLE, TIMEOUT, CIRCUIT_OPEN):
                failures.append({"agent": agent, "error_class": outcome.get("error_class"), "error": outcome.get("error")})
                continue  # fail over to the next peer with the same capability
            status = {"COMPLETED": "ACCEPTED", "REQUIRES_APPROVAL": "QUEUED"}.get(outcome["status"], "REJECTED")
            return {"status": status, "agent_name": outcome["agent_name"], "mission_id": mission_id,
                    "metadata": {**outcome, "priority": priority, "candidates": candidates, "failovers": failures}}

        return {"status": "REJECTED", "agent_name": "None", "mission_id": mission_id,
                "metadata": {"reason": f"No reachable peer in {candidates} could run '{objective}'",
                             "candidates": candidates, "failovers": failures}}

    async def negotiate_and_delegate(
        self,
        target_agent: str,
        objective: str,
        session_id: str,
        shared_beliefs: Optional[List[Dict]] = None,
        tool: Optional[str] = None,
        tool_args: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Back-compat: delegate `objective` to a named peer (now an MCP tool call)."""
        return await self.recruit_ranger(
            specialty=objective, objective=objective,
            context={"agent": target_agent, "tool": tool, "tool_args": tool_args,
                     "session_id": session_id, "shared_beliefs": shared_beliefs or []},
        )

    # ---------------------------------------------------------------- capabilities
    async def find_agents_with_capability(self, capability: str) -> List[str]:
        """Peers (never this agent) whose Consul `capabilities` meta lists exactly this capability."""
        wanted = capability.strip().lower()
        agents = await self.consul.list_agents()
        return [a.name for a in agents
                if wanted in [c.lower() for c in a.capabilities] and not self._is_self(a.name)]

    async def call_capability(self, capability: str, tool: str, arguments: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Run `tool` on the first healthy peer that advertises `capability` and has the tool.
        Returns the call_tool outcome: {status: COMPLETED | REQUIRES_APPROVAL | FAILED, agent_name, result | error}.
        """
        candidates = await self.find_agents_with_capability(capability)
        if not candidates:
            return {"status": "FAILED", "agent_name": None, "tool": tool,
                    "error": f"No agent advertises capability '{capability}'"}
        last: Dict[str, Any] = {}
        for agent in candidates:
            if _breaker(agent).is_open():
                last = {"status": "FAILED", "agent_name": agent, "tool": tool, "error_class": CIRCUIT_OPEN,
                        "error": f"{agent} is failing; skipped for now"}
                continue
            try:
                tiers = await self.list_tools(agent)
            except Exception as e:
                last = {"status": "FAILED", "agent_name": agent, "tool": tool, "error": str(e)}
                continue
            if tool not in tiers:
                continue
            last = await self.call_tool(agent, tool, arguments or {}, tiers[tool])
            if last.get("status") in ("COMPLETED", "REQUIRES_APPROVAL"):
                return last
        return last or {"status": "FAILED", "agent_name": None, "tool": tool,
                        "error": f"No agent with capability '{capability}' exposes tool '{tool}'"}

    async def _web(self, capability: str, tool: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        outcome = await self.call_capability(capability, tool, arguments)
        if outcome.get("status") == "COMPLETED":
            result = outcome.get("result")
            result = result if isinstance(result, dict) else {"result": result}
            return {**result, "_helper": outcome.get("agent_name")}
        return {"attained": False, "error": outcome.get("error") or outcome.get("status"),
                "_helper": outcome.get("agent_name")}

    async def research(self, question: str, focus: Optional[str] = None, max_sources: int = 4) -> Dict[str, Any]:
        """Search the web, read the top sources, return {answer, confidence, sources, gaps, untrusted}."""
        return await self._web("web-research", "research",
                               {"question": question, "focus": focus, "max_sources": max_sources})

    async def web_search(self, query: str, max_results: int = 8, time_range: Optional[str] = None) -> Dict[str, Any]:
        """{query, results: [{url, title, snippet}], count, untrusted}."""
        return await self._web("web-search", "web_search",
                               {"query": query, "max_results": max_results, "time_range": time_range})

    async def fetch_page(self, url: str, max_chars: int = 6000) -> Dict[str, Any]:
        """One public page as cleaned markdown: {url, markdown, truncated, length, untrusted}."""
        return await self._web("web-research", "fetch_page", {"url": url, "max_chars": max_chars})

    async def extract_page(self, url: str, schema: Dict[str, Any], instructions: Optional[str] = None) -> Dict[str, Any]:
        """Fetch a page and extract JSON matching `schema` (JSON Schema): {url, data, untrusted}."""
        return await self._web("web-research", "extract_page",
                               {"url": url, "schema": schema, "instructions": instructions})
