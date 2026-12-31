"""
Gateway Interrogator Service
============================
Provides WebSocket-based communication with the GuardianHub Gateway for:
- Agent lifecycle management (create, register, connect)
- Tool execution (via agent sessions)
- Mission orchestration and monitoring
- Capability manifest scanning

Logging Levels:
- DEBUG: WebSocket packet details, raw payloads
- INFO: Major operations (connect, execute, complete)
- WARNING: Retries, reconnections, hot-reloads
- ERROR: Failures, violations, timeouts
"""

import asyncio
import hashlib
import json
import os
import re
import socket


import time
import uuid
from typing import Dict, Any, List, Optional

import httpx
import websockets
from websockets.exceptions import ConnectionClosed

from guardianhub import get_logger
from guardianhub.agents.services.prompt_manager import SovereignPromptRegistry
from guardianhub.config.settings import settings
from guardianhub.privacy import PrivacyUnavailable, mask_messages

# ============================================================================
# CONFIGURATION & CONSTANTS
# ============================================================================

logger = get_logger(__name__)


# Same source as every other OpenClaw client in the SDK (openclaw_http_client, sovereign_base_client):
# the gateway's own token (OpenClaw reads OPENCLAW_GATEWAY_TOKEN from its gateway-token Secret).
GATEWAY_TOKEN = (
    settings.credentials.get("OPENCLAW_GATEWAY_TOKEN")
    or os.getenv("OPENCLAW_GATEWAY_TOKEN", "")
)


def _token_fingerprint(token: Optional[str]) -> str:
    """'set (sha256:ab12cd34, 43 chars)' / 'NOT SET': enough to compare which token two services use, nothing to
    authenticate with."""
    if not token:
        return "NOT SET"
    return f"set (sha256:{hashlib.sha256(token.encode()).hexdigest()[:8]}, {len(token)} chars)"


# GATEWAY_WS_URL = "ws://guardianhub:18789/ws"
# GATEWAY_HTTP_URL = "https://guardianhub:18789"
def _credential(name: str) -> str:
    return settings.credentials.get(name) or os.getenv(name, "") or ""


# This client's paired-device identity on the gateway (OpenClaw device pairing). From Vault through settings
# (integrations/openclaw: OPENCLAW_DEVICE_ID, OPENCLAW_DEVICE_PUBLIC_KEY, OPENCLAW_DEVICE_PRIVATE_KEY) or env. It was
# hardcoded here, private key included, and shipped in every published release.
device_id = _credential("OPENCLAW_DEVICE_ID")
public_key = _credential("OPENCLAW_DEVICE_PUBLIC_KEY")
private_key_pem = _credential("OPENCLAW_DEVICE_PRIVATE_KEY")
if not (device_id and public_key and private_key_pem):
    logger.warning("⚠️ [OPENCLAW] device identity not configured (OPENCLAW_DEVICE_ID / _PUBLIC_KEY / _PRIVATE_KEY): "
                   "gateway device registration will fail")


def _pem(text: str) -> bytes:
    """PEM from Vault or env: indentation and literal "\\n" sequences removed."""
    lines = [line.strip() for line in text.replace("\\n", "\n").strip().splitlines()]
    return ("\n".join(line for line in lines if line) + "\n").encode()


# GATEWAY_WS_URL = "ws://openclaw-gateway.yantram-gate.svc.cluster.local:18789/ws"
# GATEWAY_HTTP_URL = "http://openclaw-gateway.yantram-gate.svc.cluster.local:18789"

# Shared enclave storage coordinates mapped to the hostPath volume mount
# The in-cluster Service. "guardianhub:18789" (the old default) only answered through a port-forward on the host.
CLUSTER_GATEWAY_HTTP_URL = "http://openclaw-gateway.yantram-gate.svc.cluster.local:18789"


def _setting(name: str) -> Optional[str]:
    try:
        return settings.endpoints.get(name)
    except Exception:
        return getattr(settings.endpoints, name, None)


def _ws_from_http(url: str) -> str:
    url = url.rstrip("/")
    if url.startswith("https://"):
        url = "wss://" + url[len("https://"):]
    elif url.startswith("http://"):
        url = "ws://" + url[len("http://"):]
    return url if url.endswith("/ws") else url + "/ws"


def gateway_ws_candidates() -> List[str]:
    """
    WebSocket URLs to try, in order: an explicit GATEWAY_WS_URL (env, then settings); one derived from
    OPENCLAW_GATEWAY_URL (the setting survives GH_ENDPOINTS__* env overrides, which drop the config file's other
    endpoint keys, so GATEWAY_WS_URL was always missing in-cluster); then the cluster Service.
    """
    raw = [os.getenv("GATEWAY_WS_URL"), _setting("GATEWAY_WS_URL")]
    for http in (_setting("GATEWAY_HTTP_URL"), _setting("OPENCLAW_GATEWAY_URL"), CLUSTER_GATEWAY_HTTP_URL):
        if http:
            raw.append(_ws_from_http(http))
    seen, out = set(), []
    for u in raw:
        if u and u not in seen:
            seen.add(u)
            out.append(u)
    return out


GATEWAY_HTTP_URL = (os.getenv("GATEWAY_HTTP_URL") or _setting("GATEWAY_HTTP_URL") or _setting("OPENCLAW_GATEWAY_URL")
                    or CLUSTER_GATEWAY_HTTP_URL).rstrip("/")
GATEWAY_WS_URL = gateway_ws_candidates()[0]


DEFAULT_TIMEOUT = 30.0
MISSION_TIMEOUT = 1500.0
HEARTBEAT_INTERVAL = 5.0
CONNECT_ATTEMPTS = 3


_working_ws_url: Optional[str] = None  # the last URL that connected in this process


async def connect_gateway_ws(headers: Dict[str, str], attempts: int = None, open_timeout: float = 15):
    """
    Open the gateway WebSocket. The one place every service connects through (GatewayInterrogatorSpark, the
    tool registry's GatewayInterrogator, sutram, tenant), so URL resolution and retries live in one spot.

    Tries gateway_ws_candidates() in order, the URL that worked last first; each gets a few attempts with backoff
    (the gateway takes minutes to start). An HTTP rejection (403 trusted-proxy policy, 401 token) moves straight to
    the next URL: retrying cannot change it.
    """
    global _working_ws_url
    attempts = attempts or CONNECT_ATTEMPTS
    candidates = gateway_ws_candidates()
    if _working_ws_url in candidates:
        candidates.remove(_working_ws_url)
        candidates.insert(0, _working_ws_url)
    last_error: Optional[Exception] = None
    for url in candidates:
        for attempt in range(1, attempts + 1):
            logger.info(f"[CONN] Connecting to Gateway at {url} (attempt {attempt}/{attempts})...")
            try:
                ws = await websockets.connect(url, additional_headers=headers, open_timeout=open_timeout,
                                              ping_interval=20, ping_timeout=10)
                _working_ws_url = url
                logger.info(f"[CONN] ✅ WebSocket connection established ({url})")
                return ws
            except Exception as e:
                last_error = e
                status = getattr(getattr(e, "response", None), "status_code", None)
                logger.warning(f"[CONN] ⚠️ {url}: {type(e).__name__}: {e}")
                # Retrying cannot fix an HTTP rejection (403/401) or a hostname that does not resolve (an external
                # name such as gateway.guardianhub.com inside the cluster): go straight to the next URL
                if status is not None or isinstance(e, socket.gaierror):
                    break
                if attempt < attempts:
                    await asyncio.sleep(2 ** attempt)
    logger.error(f"[CONN] ❌ Failed to connect to the gateway ({', '.join(candidates)}): {last_error}")
    raise last_error if last_error else ConnectionError("no gateway URL configured")


# `<server>__<tool>`: how prompts name an MCP tool. OpenClaw offers those through dispatch_action only
_MCP_TOOL = re.compile(r"(?<![A-Za-z0-9_:])([a-z][a-z0-9_]*?_brain)__([a-z0-9_]*[a-z0-9])(?![A-Za-z0-9_*])")


def with_tool_ids(message: Any) -> Any:
    """`message` with the way to call the MCP tools it names, or unchanged when it names none.

    An agent that calls `mailroom_brain__gmail_get_message` by that name gets "Tool ... not found" and spends calls
    searching (24 Dec: every such call failed, on more than one agent). The id OpenClaw resolves is
    `mcp:<server>:<server>__<tool>`. Every task goes through this client, so the rule is here and not in each agent.
    """
    if not isinstance(message, str):
        return message
    names = list(dict.fromkeys(m.group(0) for m in _MCP_TOOL.finditer(message)))
    if not names:
        return message
    server = names[0].split("__", 1)[0]
    ids = "\n".join(f"- `mcp:{n.split('__', 1)[0]}:{n}`" for n in names)
    # Before the task: what a task asks for last, its result line, stays last
    return (f"How to call a tool: a tool written as `<server>__<tool>` is called through `dispatch_action`, "
            f"with `id` = `mcp:<server>:<server>__<tool>` (the server's name twice) and `args` = its arguments, e.g. "
            f"`dispatch_action(id=\"mcp:{server}:{names[0]}\", args={{...}})`. By its name alone it is not found; do not "
            f"search for a tool that is named here. The ids of the tools named in this task:\n{ids}\n\n{message}")


class GatewayInterrogatorSpark:
    def __init__(self):

        # Never log the token itself (it was logged in full, into every service's logs and Loki): only whether
        # one is set and a short fingerprint to tell which one is in use.
        logger.info(f"Initializing GatewayInterrogatorSpark | gateway token: {_token_fingerprint(GATEWAY_TOKEN)}")
        self.ws = None
        self._headers = {
            "Authorization": f"Bearer {GATEWAY_TOKEN}",
            "Origin": "http://localhost:18789",
            "Host": "localhost:18789"
        }

    # ============================================================================
    # CONNECTION MANAGEMENT
    # ============================================================================

    async def connect(self) -> websockets.WebSocketClientProtocol:
        """Establish WebSocket connection to Gateway."""
        if self.ws is not None:
            logger.debug("[CONN] WebSocket already connected, reusing existing connection")
            return self.ws

        self.ws = await connect_gateway_ws(self._headers)
        return self.ws

    async def disconnect(self) -> None:
        """Gracefully close WebSocket connection."""
        if self.ws:
            logger.info("[CONN] Closing WebSocket connection...")
            await self.ws.close()
            self.ws = None
            logger.info("[CONN] ✅ Connection closed")
        else:
            logger.debug("[CONN] No active connection to close")

    # ============================================================================
    # MANIFEST & DISCOVERY
    # ============================================================================

    async def get_physical_tool_inventory(self) -> Dict[str, Any]:
        """
        Enumerate ALL executable physical tools before planning.
        """

        inventory = {
            "agents": [],
            "tool_count": 0,
            "skills_count": 0
        }

        agents_req = str(uuid.uuid4())

        await self.ws.send(json.dumps({
            "type": "req",
            "id": agents_req,
            "method": "agents.list",
            "params": {}
        }))

        agents_resp = await self._wait_for_response(agents_req)

        agents = agents_resp.get("payload", {}).get("agents", [])

        for agent in agents:

            aid = agent["id"]

            # -----------------------------
            # TOOLS
            # -----------------------------
            tools_req = str(uuid.uuid4())

            await self.ws.send(json.dumps({
                "type": "req",
                "id": tools_req,
                "method": "tools.catalog",
                "params": {"agentId": aid}
            }))

            tools_resp = await self._wait_for_response(tools_req)

            groups = tools_resp.get("payload", {}).get("groups", [])

            normalized_tools = []

            for group in groups:
                for tool in group.get("tools", []):
                    normalized_tools.append({
                        "group": group.get("label"),
                        "tool_id": tool.get("id"),
                        "label": tool.get("label"),
                        "description": tool.get("description"),
                        "profiles": tool.get("defaultProfiles", [])
                    })

            # -----------------------------
            # SKILLS
            # -----------------------------
            skills_req = str(uuid.uuid4())

            await self.ws.send(json.dumps({
                "type": "req",
                "id": skills_req,
                "method": "skills.status",
                "params": {"agentId": aid}
            }))

            skills_resp = await self._wait_for_response(skills_req)

            eligible_skills = [
                s for s in skills_resp.get("payload", {}).get("skills", [])
                if s.get("eligible")
            ]

            inventory["agents"].append({
                "agent_id": aid,
                "tools": normalized_tools,
                "skills": eligible_skills
            })

            inventory["tool_count"] += len(normalized_tools)
            inventory["skills_count"] += len(eligible_skills)

        return inventory


    async def get_capability_manifest(self) -> List[Dict[str, Any]]:
        """
        Deep-scans the Gateway to provide Sutram with a manifest of all
        available agents, tools, and statutory skills.
        """

        logger.info("[MANIFEST] 📡 Scanning cluster capability manifest...")

        # 1. List Agents
        agents_id = str(uuid.uuid4())
        logger.info(f"[MANIFEST] Requesting agent list (req_id: {agents_id})")

        request_msg = {"type": "req", "id": agents_id, "method": "agents.list", "params": {}}
        logger.info(f"[MANIFEST] 📤 Sending request: {json.dumps(request_msg)}")

        await self.ws.send(json.dumps(request_msg))
        agents_resp = await self._wait_for_response(agents_id)



        logger.debug(f"[MANIFEST] 📥 Raw agents response: {json.dumps(agents_resp, indent=2)}")

        if not agents_resp:
            logger.error("[MANIFEST] ❌ No response received for agents.list request")
            return []

        if not agents_resp.get("ok"):
            logger.error(f"[MANIFEST] ❌ Agents list request failed: {agents_resp.get('error', 'Unknown error')}")
            return []

        agents = agents_resp.get("payload", {}).get("agents", [])

        # 🎯 FIX 1: Extract ONLY Agent IDs and Names for concise logging
        online_agent_summary = [
            f"{a.get('id', 'unknown')} ({a.get('name', 'Unnamed Agent')})"
            for a in agents
        ]
        logger.info(f"[MANIFEST] 📋 Found {len(agents)} agent(s) online")

        if agents:
            logger.info(f"[MANIFEST] 📋 Found {len(agents)} agent(s) online: {online_agent_summary}")
        else:
            logger.warning("[MANIFEST] ⚠️ No agents found in Gateway response")
            logger.warning(f"[MANIFEST] 🔍 Full payload: {json.dumps(agents_resp.get('payload', {}), indent=2)}")

        manifest = []

        for agent in agents:
            aid = agent['id']
            logger.debug(f"[MANIFEST] 🔍 Inspecting agent: {aid}")

            # 2. Get Tools (The Muscle)
            tools_id = str(uuid.uuid4())
            await self.ws.send(
                json.dumps({"type": "req", "id": tools_id, "method": "tools.catalog", "params": {"agentId": aid}}))
            tools_resp = await self._wait_for_response(tools_id)
            tool_groups = tools_resp.get("payload", {}).get("groups", [])
            tool_count = sum(len(g.get("tools", [])) for g in tool_groups)

            # 3. Get Skills (The Statutory Logic)
            skills_id = str(uuid.uuid4())
            await self.ws.send(
                json.dumps({"type": "req", "id": skills_id, "method": "skills.status", "params": {"agentId": aid}}))
            skills_resp = await self._wait_for_response(skills_id)
            skills = [s for s in skills_resp.get("payload", {}).get("skills", []) if s.get("eligible")]

            logger.debug(f"[MANIFEST]   └─ {aid}: {tool_count} tools, {len(skills)} skills, status={agent.get('status')}")

            manifest.append({
                "agent": aid,
                "status": agent.get("status"),
                "tools": tool_groups,
                "skills": skills
            })

        logger.info(f"[MANIFEST] ✅ Manifest complete: {len(manifest)} agent(s) documented")
        return manifest

    async def get_mission_dna_manifest(self, registry: SovereignPromptRegistry) -> Dict[str, Any]:
        """
        Synchronizes Physical Roster from Gateway with Logical DNA from Langfuse.
        """
        EXCLUDED_AGENTS = {"main", "sutram-ingress-gatekeeper"}
        logger.info("[MANIFEST] 🧬 Hydrating mission DNA from registry...")

        raw_manifest = await self.get_capability_manifest()
        dna_manifest = {}

        # Define the exclusion set for cleaner O(1) lookups

        for entry in raw_manifest:
            agent_id = entry["agent"]
            dna_manifest[agent_id] = {
                "tools": entry["tools"],
                "capabilities": entry.get("skills", []),
                "dna": {}
            }

            # Only hydrate DNA for non-infrastructure agents
            if agent_id not in EXCLUDED_AGENTS:
                logger.info(f"[MANIFEST] 🧬 [{agent_id}] Hydrating Sovereign DNA...")
                for aspect in ["IDENTITY", "SOUL", "HEARTBEAT"]:
                    dna_prompt = registry._get_raw_template(f"workspace/agents/{agent_id}/{aspect}")
                    if dna_prompt:
                        dna_manifest[agent_id]["dna"][aspect] = dna_prompt.prompt
                        logger.debug(f"[MANIFEST] 🧬 [{agent_id}] Hydrated {aspect}")
                    else:
                        logger.warning(f"[MANIFEST] ⚠️ [{agent_id}] Missing DNA aspect: {aspect}")
            else:
                logger.info(f"[MANIFEST] 🏗️ [{agent_id}] Infrastructure agent detected. Skipping DNA hydration.")

        logger.info(f"[MANIFEST] ✅ DNA hydration complete for {len(dna_manifest)} agent(s)")
        return dna_manifest

    # ============================================================================
    # RESPONSE HANDLING & MONITORING
    # ============================================================================

    async def reset_and_settle(self, session_key: str):
        """Reset the session and block until the neural pipeline is stable."""
        reset_id = str(uuid.uuid4())
        logger.info(f"♻️  Resetting session: {session_key}")

        await self.ws.send(json.dumps({
            "type": "req",
            "id": reset_id,
            "method": "sessions.reset",
            "params": {"key": session_key}
        }))

        await self._wait_for_response(reset_id)

        # 🎯 MANDATORY NEURAL SETTLE
        # The 'Received request before initialization' error happens in this 2s window
        logger.info("⏳ Neural Settle: Waiting for LexGuard MCP handshake to complete...")
        await asyncio.sleep(2.5)

        # Verify readiness before returning
        # Wait until MCP tools are actually visible
        logger.info("⏳ Waiting for MCP tool hydration...")

        agent_name = session_key.split(":")[1]

        # for attempt in range(20):
        #
        #     manifest = await self.get_physical_tool_inventory()
        #
        #     found = False
        #
        #     for agent in manifest.get("agents", []):
        #
        #         if agent.get("agent_id") != agent_name:
        #             continue
        #
        #         tool_names = [
        #             t.get("tool_id", "")
        #             for t in agent.get("tools", [])
        #         ]
        #
        #         logger.info(f"[HYDRATION] Tools visible: {tool_names}")
        #
        #         if any("audit_pii" in t for t in tool_names):
        #             found = True
        #             break
        #
        #     if found:
        #         logger.info("✅ MCP tools hydrated successfully")
        #         return
        #
        #     await asyncio.sleep(1)

        # raise RuntimeError("MCP hydration timeout: audit_pii never appeared")


    async def wait_for_actual_completion(self, req_id: str, timeout: float = 500.0) -> Dict[str, Any]:
        """
        Enhanced Mission Monitor with elaborative logging for:
        - Tool Invocation ([TOOL_START] + [INPUT])
        - Command Execution results ([COMMAND_RESULT])
        - Final Agent Summary ([FINAL_RESPONSE])
        """
        logger.info(f"[MONITOR] ⏳ Observing Mission Lifecycle: {req_id}")
        start_time = asyncio.get_event_loop().time()
        tool_calls_history = []
        tool_results = {}  # 🎯 ADD THIS: Store the actual results

        while (asyncio.get_event_loop().time() - start_time) < timeout:
            try:
                # activity.heartbeat("Checking for Openclaw Exection..")
                msg = await asyncio.wait_for(self.ws.recv(), timeout=1.0)
                data = json.loads(msg)
                event = data.get("event")
                payload = data.get("payload", {})
                stream_type = payload.get("stream")

                # 1. ELABORATIVE TOOL LOGGING (Inputs & Lifecycle)
                # if event not in ["heartbeat", "agent", "chat"]:
                # This is likely where the arguments are hiding (Event: 'call' or 'message')
                # logger.info(f"\n[SIDE-CHANNEL] 📡 Observed Event: {event} | Stream: {stream_type}")
                # logger.info(f"[PAYLOAD] {json.dumps(payload, indent=2)}")

                if event == "agent" and stream_type == "item":
                    item = payload.get("data", {})

                    # 🕵️ DEBUG INJECTION: Print the raw item structure to see where args are hiding
                    logger.info(f"[RAW_ITEM_DEBUG] Keys: {list(item.keys())} | Data: {json.dumps(item)}")

                    if item.get("kind") in ["call", "thought"]:
                        logger.info(f"[THOUGHT/CALL] 🧠 Model intent: {item.get('text') or item.get('content')}")

                    if item.get("kind") == "tool":
                        # If 'arguments' is missing from the 'tool' item, look at 'call_metadata'
                        # Some NIM versions nest arguments inside a separate metadata object
                        logger.info(
                            f"   |-- [VICINITY] Kind: {item.get('kind')} | Content: {item.get('text') or item.get('content')}")
                        args = item.get("arguments") or item.get("call_metadata", {}).get("args") or {}
                        logger.info(f"\n[TOOL_START] 📥 Invoking: {item.get('name')}")
                        logger.info(f"[INPUT] {json.dumps(args, indent=2)}")

                        tool_name = item.get("name")
                        phase = item.get("phase")

                        if phase == "start":
                            # Check multiple possible keys for arguments
                            logger.info(f"\n[TOOL_START] 📥 Invoking: {tool_name}")
                            args = item.get("arguments") or payload.get("data", {}).get(
                                "arguments") or "Check side-channel payload"

                            logger.info(f"\n[TOOL_START] 📥 Invoking: {tool_name}")
                            logger.info(f"[INPUT] {json.dumps(args, indent=2)}")

                            # 🕵️ DEEP VICINITY LOGGING
                            # We iterate through all keys to find where the 70B hidden parameters are
                            interesting_keys = [k for k in item.keys() if
                                                k not in ['itemId', 'phase', 'kind', 'status']]
                            for key in interesting_keys:
                                val = item.get(key)
                                if val:
                                    logger.info(f"   |-- [METADATA] {key}: {val}")

                            # Check for the specific Harmony 'recipient' logic we found in the source
                            if "recipient" in str(item):
                                logger.info(f"   |-- [PROTOCOL] Harmony Recipient Detected: {item.get('recipient')}")
                                if item.get("kind") == "tool" and item.get("phase") == "end":
                                    # 🎯 CAPTURE THE RAW RESULT DATA
                                    tool_name = item.get("name")
                                    tool_output = item.get("result", {})
                                    tool_results[tool_name] = tool_output
                                    logger.info(f"[TOOL_END] 📤 Captured result from: {tool_name}")
                        if item.get("phase") == "end" and item.get("status") == "failed":
                            error_detail = item.get("error")
                            logger.error(f"❌ [TOOL_ERROR] {tool_name} failed validation!")
                            logger.error(f"📝 [ERROR_DETAIL] {error_detail}")

                # 2. ELABORATIVE EXECUTION LOGGING (Outputs)
                if event == "agent" and stream_type == "command_output":
                    cmd_data = payload.get("data", {})
                    if cmd_data.get("phase") == "end":
                        # This captures the raw shell/python output from runtime:exec
                        output = cmd_data.get("output", "No output")
                        logger.info(f"\n[COMMAND_RESULT] 🖥️ STDOUT:\n---\n{output}\n---")

                # 3. FINAL RESPONSE LOGGING
                if event == "chat" and stream_type == "delta":
                    delta_text = payload.get("delta", {}).get("content", "")
                    if delta_text:
                        logger.info(f"   |-- [LLM_WHISPER] Raw Chunk: {delta_text}")

                if event == "chat":
                    state = payload.get("state")
                    payload_data = payload.get("message", {})
                    content = payload_data.get("content", [])
                    final_text = "".join([b.get("text", "") for b in content if b.get("type") == "text"])
                    logger.info(f"final_text {final_text}")
                    logger.info(f"state {state}")
                    if state == "final":
                        content = payload.get("message", {}).get("content", [])
                        final_text = "".join([b.get("text", "") for b in content if b.get("type") == "text"])
                        logger.info(f"\n[FINAL_RESPONSE] 🏁 Agent Conclusion:\n{final_text}")
                        logger.info(f"[MONITOR] ✅ Mission sequence complete. Chain: {' -> '.join(tool_calls_history)}")
                        return payload

                # 4. LIFECYCLE CLOSURE
                # 4. LIFECYCLE CLOSURE
                if event == "agent" and stream_type == "lifecycle":
                    if payload.get("data", {}).get("phase") == "end":
                        # 🎯 THE FIX: Only exit if we actually saw work happen
                        if tool_calls_history:
                            logger.info(
                                f"[MONITOR] ✅ Lifecycle closed. Chain: {' -> '.join(tool_calls_history)}")
                            return {
                                "attained": True,
                                "tools_executed": tool_results,
                                "final_payload": payload
                            }
                        else:
                            # If no tools fired, it's just a system init packet. Stay in the loop.
                            logger.debug("[MONITOR] Ignoring early system lifecycle end, awaiting Spark 70B...")
                            continue

            except asyncio.TimeoutError:
                continue

        logger.warning(f"[MONITOR] ⏱️ Mission timed out after {timeout}s.")
        return {"error": "Timeout", "attained": False}

    async def _wait_for_response(self, req_id: str, timeout: float = 20.0) -> Optional[Dict[str, Any]]:
        """
        Wait for a specific response packet matching the request ID.
        Ignores background events (health, presence).
        """
        logger.debug(f"[RESPONSE] ⏳ Waiting for response to req_id: {req_id[:8]}... (timeout: {timeout}s)")
        start_time = asyncio.get_event_loop().time()
        packets_ignored = 0

        while (asyncio.get_event_loop().time() - start_time) < timeout:
            try:
                msg = await asyncio.wait_for(self.ws.recv(), timeout=1.0)
                await asyncio.sleep(0.01)  # 🎯 ADD THIS: Prevents buffer flooding on GTX 1650
                resp = json.loads(msg)
                if not isinstance(resp, dict):
                    packets_ignored += 1
                    continue
                packet_type = resp.get("type")
                packet_id = resp.get("id")

                # Log all received packets for debugging
                # logger.info(f"[RESPONSE] 📨 Received packet: type={packet_type}, id={packet_id}, full={json.dumps(resp, indent=2)}")

                if packet_type == "res" and packet_id == req_id:
                    logger.info(f"[RESPONSE] ✅ Received matching response for {req_id[:8]}...")
                    # logger.info(f"[RESPONSE] 📥 Response content: {json.dumps(resp, indent=2)}")
                    return resp

                packets_ignored += 1
                if packets_ignored <= 3 or packets_ignored % 10 == 0:
                    logger.debug(f"[RESPONSE] 📩 Ignored background packet: {packet_type} (total ignored: {packets_ignored})")

            except asyncio.TimeoutError:
                continue
            except ConnectionClosed as e:
                # A closed socket raises on every recv(): stop now instead of spinning until the timeout.
                logger.warning(f"[RESPONSE] 🔌 Connection closed while waiting for {req_id[:8]}...: {e}")
                return None
            except json.JSONDecodeError as e:
                logger.error(f"[RESPONSE] ❌ JSON decode error: {e}, raw_msg: {msg}")
                continue
            except Exception as e:
                # Anything else is not a bad packet we can skip; retrying would just raise again.
                logger.error(f"[RESPONSE] ❌ Unexpected error waiting for {req_id[:8]}...: {e!r}")
                return None

        logger.warning(f"[RESPONSE] ⏱️ Timeout waiting for {req_id[:8]}... after {timeout}s ({packets_ignored} packets ignored)")
        return None

    # ============================================================================
    # AGENT LIFECYCLE MANAGEMENT
    # ============================================================================

    # -----------------------------------------------------------------------------
    # FINAL DEVICE-ATTESTED GATEWAY REGISTRATION
    # -----------------------------------------------------------------------------

    async def register_self_with_gateway(self) -> Optional[Dict[str, Any]]:
        """Handshake aligned with the confirmed 'Paired' state."""
        logger.info("[REGISTER] 🚀 Attesting session for Paired Device...")
        ws = await self.connect()

        # 1. Capture the Challenge (Must use the server's TS)
        init_msg = await asyncio.wait_for(ws.recv(), timeout=5.0)
        parsed = json.loads(init_msg)
        payload = parsed.get("payload", {})
        connect_nonce = str(payload.get("nonce"))
        server_ts = str(payload.get("ts"))

        # 2. Identity Data (Verified from your 'devices list' output)

        # 2. THE SCOPES (Alphabetical order is still best practice for v3)
        json_scopes = [
            "operator.admin", "operator.approvals", "operator.pairing",
            "operator.read", "operator.talk.secrets", "operator.write"
        ]
        signature_scopes = ",".join(sorted(json_scopes))


        # 4. Canonical Payload Assembly
        # Format: deviceId:role:scopes:signedAt:nonce
        # 3. THE CANONICAL PAYLOAD (v3 format) 🎯
        # Pattern: v3|deviceId|clientId|clientMode|role|scopes|signedAtMs|token|nonce|platform|deviceFamily
        canonical_payload = (
            f"v3|"
            f"{device_id}|"
            f"cli|"
            f"cli|"
            f"operator|"
            f"{signature_scopes}|"
            f"{str(server_ts).strip()}|"
            f"{GATEWAY_TOKEN}|"
            f"{str(connect_nonce).strip()}|"
            f"darwin|"
            f""  # Empty deviceFamily
        )
        # Try removing the trailing pipe if there is no deviceFamily
        # canonical_payload = (
        #     f"v3|{device_id}|cli|cli|operator|{signature_scopes}|"
        #     f"{server_ts}|{token}|{connect_nonce}|macos"
        # )
        # Note: No trailing | if deviceFamily is null/empty
        logger.debug(f"[REGISTER] ✍️ Canonical: {canonical_payload}")

        # 5. Ed25519 Signing
        from cryptography.hazmat.primitives.serialization import load_pem_private_key
        import base64

        private_key_obj = load_pem_private_key(_pem(private_key_pem), password=None)
        signature_bytes = private_key_obj.sign(canonical_payload.encode("utf-8"))

        # 🎯 THE FIX: URL-safe Base64, NO PADDING
        signature_b64 = base64.b64encode(signature_bytes).decode("utf-8").rstrip("=")
        # signature_b64 = base64.urlsafe_b64encode(signature_bytes).decode("utf-8").rstrip("=")

        # 6. Dispatch
        req_id = str(uuid.uuid4())
        registration_msg = {
            "id": req_id,
            "type": "req",
            "method": "connect",
            "params": {
                "minProtocol": 1, "maxProtocol": 10,
                "client": {"id": "cli", "version": "1.0.0", "mode": "cli", "platform": "darwin"},
                "auth": {"token": GATEWAY_TOKEN},
                "device": {
                    "id": device_id,
                    "publicKey": public_key,  # From JSON
                    "signedAt": int(server_ts),
                    "nonce": connect_nonce,
                    "signature": signature_b64
                },
                "role": "operator",
                "scopes": json_scopes,
                "caps": ["*"]
            }
        }
        # logger.info(f" Registration Request: {registration_msg}")

        await ws.send(json.dumps(registration_msg))
        return await self._wait_for_response(req_id)





    async def interrogate(self):
        try:
            agents_req_id = str(uuid.uuid4())
            await self.ws.send(json.dumps({
                "type": "req", "id": agents_req_id, "method": "agents.list", "params": {}
            }))

            agents_resp = await self._wait_for_response(agents_req_id)
            agents = agents_resp.get("payload", {}).get("agents", [])
            logger.info(f"🛰️ [ROSTER] agents.list: {len(agents)} agent(s)")
            logger.debug(f"🛰️ [ROSTER] agents.list response: {agents_resp}")

            full_roster = []

            # 3. Loop through Agents to find their Skills
            for agent in agents:
                aid = agent['id']
                logger.info(f"🔍 Deep-Scanning Agent: {aid}")

                tools_req_id = str(uuid.uuid4())
                await self.ws.send(json.dumps({
                    "type": "req",
                    "id": tools_req_id,
                    "method": "tools.catalog",
                    "params": {"agentId": aid}
                }))

                tools_resp = await self._wait_for_response(tools_req_id)
                payload = tools_resp.get("payload", {})
                groups = payload.get("groups", [])

                capabilities = []
                for group in groups:
                    for tool in group.get("tools", []):
                        capabilities.append({
                            "tool_id": tool["id"],
                            "description": tool.get("description", ""),
                            "group": group.get("label", "General")
                        })

                skills_req_id = str(uuid.uuid4())
                await self.ws.send(json.dumps({
                    "type": "req",
                    "id": skills_req_id,
                    "method": "skills.status",
                    "params": {"agentId": aid}
                }))

                skills_resp = await self._wait_for_response(skills_req_id)
                all_skills = skills_resp.get("payload", {}).get("skills", [])


                # Filter for the skills we actually care about for LexGuard
                # 🎯 The "Simple Filter": Only show me what's actually usable right now
                active_ready_skills = [
                    {
                        "name": s.get("name"),
                        "skillKey": s.get("skillKey"),
                        "source": s.get("source"),
                        "emoji": s.get("emoji"),
                        "description": s.get("description"),
                        "requirements": s.get("requirements"),
                        "missing": s.get("requirements"),
                        "bins": s.get("eligible"),
                        "configChecks": s.get("eligible"),
                        "eligible": s.get("eligible")
                    }
                    for s in all_skills if s.get("eligible") or s.get("name") == "LexGuard Compliance Skill"
                ]
                # # 📝 Print a clean, human-readable table
                # print(f"\n--- 🛰️  {aid} Capability Report ---")
                # for skill in active_ready_skills:
                #     print(f"[{skill['status']}] {skill['name']} ({skill['source']})")
                # print("-------------------------------------------\n")

                full_roster.append({
                    "agent_id": aid,
                    "model": agent.get("model", {}).get("primary"),
                    "capabilities": capabilities,
                    "skills": active_ready_skills
                })

            logger.info(f"🛰️ [ROSTER] interrogated {len(full_roster)} agent(s): "
                        f"{[(r['agent_id'], len(r['capabilities']), len(r['skills'])) for r in full_roster]} "
                        f"(agent, tools, skills)")
            logger.debug(f"🛰️ [ROSTER] full roster: {full_roster}")
            return full_roster

        except Exception as e:
            logger.error(f"❌ WebSocket Interrogation failed: {e}")
            return None

    # ============================================================================
    # TOOL EXECUTION
    # ============================================================================

    async def execute_tool_http(self, agent_id: str, tool_name: str, tool_args: dict,
                                   session_id: str = None) -> Any:
        """
        Direct tool execution via HTTP with admin scope.
        """
        target_session = session_id or f"agent:{agent_id}:{agent_id}"
        url = f"{GATEWAY_HTTP_URL}/tools/invoke"

        headers = {
            "Authorization": f"Bearer {GATEWAY_TOKEN}",
            "Content-Type": "application/json",
            "x-openclaw-scopes": "operator.admin,fs,runtime"
        }
        payload = {
            "tool": tool_name,
            "action": "json",
            "args": tool_args,
            "sessionKey": target_session,
            "dryRun": "false"

        }

        logger.info(f"[TOOL] 📡 HTTP invoke: {tool_name} (session: {target_session})")
        logger.debug(f"[TOOL]   └─ args: {tool_args}")

        async with httpx.AsyncClient() as client:
            resp = await client.post(url, headers=headers, json=payload,timeout=30)
            data = resp.json()

        if not data.get("ok"):
            error_msg = data.get('error', {}).get('message', 'Unknown error')
            logger.error(f"[TOOL] ❌ HTTP execution failed: {error_msg}")
            raise Exception(f"Tool failed: {error_msg}")

        logger.debug(f"[TOOL] ✅ Execution successful")
        return data.get("result")

    async def _call(self, method: str, params: Dict[str, Any], timeout: float = 30.0) -> Dict[str, Any]:
        req_id = str(uuid.uuid4())
        await self.ws.send(json.dumps({"type": "req", "id": req_id, "method": method, "params": params}))
        return await self._wait_for_response(req_id, timeout=timeout) or {}

    @staticmethod
    def _blocks(message: Dict[str, Any]) -> List[Dict[str, Any]]:
        content = message.get("content")
        if isinstance(content, str):
            return [{"type": "text", "text": content}]
        return [b for b in (content or []) if isinstance(b, dict)]

    @classmethod
    def _find_marker(cls, messages: List[Dict[str, Any]], marker: str) -> str:
        """The latest assistant text, or tool-call argument string, that contains `marker` ('' if none)."""
        def strings(value: Any):
            if isinstance(value, str):
                if value[:1] in "{[":
                    try:
                        value = json.loads(value)
                    except (ValueError, TypeError):
                        yield value
                        return
                    yield from strings(value)
                    return
                yield value
            elif isinstance(value, dict):
                for v in value.values():
                    yield from strings(v)
            elif isinstance(value, list):
                for v in value:
                    yield from strings(v)

        for m in reversed(messages):
            if m.get("role") != "assistant":
                continue
            for b in reversed(cls._blocks(m)):
                if b.get("type") == "text":
                    candidates = [b.get("text") or ""]
                elif b.get("type") == "toolCall":
                    candidates = list(strings(b.get("arguments")))
                else:
                    continue
                for text in candidates:
                    # a JSON object after the marker, not a passing mention of it
                    if marker in text and "{" in text.split(marker, 1)[1]:
                        return text
        return ""

    @staticmethod
    def _run_failure(messages: List[Any]) -> Optional[str]:
        """OpenClaw's record that the run ended without a reply (custom message 'run-failed-before-reply')."""
        for m in reversed(messages or []):
            if not isinstance(m, dict):
                continue
            inner = m.get("message") if isinstance(m.get("message"), dict) else {}
            if "run-failed-before-reply" in (m.get("customType"), inner.get("customType")):
                details = m.get("details") or inner.get("details") or {}
                return str(details.get("error") or m.get("content") or inner.get("content") or "no answer was returned")
            if (m.get("role") or inner.get("role")) == "user":
                return None          # only failures after the latest prompt count
        return None

    # Assistant rows OpenClaw writes into a session itself, not the agent's reply (OpenClaw
    # transcript-only-openclaw-assistant: provider "openclaw" with these models, or an openclawDeliveryMirror marker):
    # skill-review "💾 Learned: ..." notices, model-fallback notices, channel delivery mirrors.
    _OPENCLAW_NOTE_MODELS = ("delivery-mirror", "gateway-injected", "automation-result")
    _OPENCLAW_NOTE_TEXT = ("💾 Learned:",)

    @classmethod
    def _is_openclaw_note(cls, m: Any) -> bool:
        """A row OpenClaw added to the transcript (a notice), not something the agent said. The skill review's
        "💾 Learned: ..." notice, appended after the agent's turn, was read as the investigator's answer in 7 aiops
        runs on 20-21 Dec (UNPARSED: no AIOPS_INVESTIGATION_RESULT)."""
        if not isinstance(m, dict) or m.get("role") != "assistant":
            return False
        if str(m.get("provider") or "") == "openclaw" and str(m.get("model") or "") in cls._OPENCLAW_NOTE_MODELS:
            return True
        if isinstance(m.get("openclawDeliveryMirror"), dict) and m["openclawDeliveryMirror"].get("kind"):
            return True
        text = "".join(b.get("text", "") for b in cls._blocks(m) if b.get("type") == "text").lstrip()
        return text.startswith(cls._OPENCLAW_NOTE_TEXT)

    @classmethod
    def _is_empty_final(cls, m: Dict[str, Any]) -> bool:
        """An assistant turn that ended with no text and no tool call."""
        if not isinstance(m, dict) or m.get("role") != "assistant":
            return False
        blocks = cls._blocks(m)
        return (not any(b.get("type") == "toolCall" for b in blocks)
                and not "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
                and str(m.get("stopReason") or "stop") in ("stop", "error", "aborted"))

    RESULT_REMINDER_GRACE_S = 120.0

    @staticmethod
    def result_reminder(marker: str) -> str:
        return (f"Your reply has no {marker} line. Reply now with only that line and its JSON object, exactly as the "
                f"task asked, from what you have already found. Run no more commands.")

    @staticmethod
    async def _masked(*texts: Optional[str]) -> List[Optional[str]]:
        done = await mask_messages([{"role": "user", "content": t} for t in texts])
        return [m["content"] for m in done]

    async def run_agent_task(self, agent_id: str, message: str, session_label: Optional[str] = None,
                             timeout: float = 900.0, poll_interval: float = 8.0,
                             on_progress: Any = None, result_marker: Optional[str] = None,
                             on_messages: Any = None, max_tool_calls: Optional[int] = None,
                             wrap_up_message: Optional[str] = None, wrap_up_grace: float = 120.0,
                             masked: bool = False) -> Dict[str, Any]:
        """
        Run one task on an OpenClaw agent and wait for its answer.

        Creates session agent:<agent_id>:<label>, sends `message`, then reads chat.history until the last message
        is an assistant reply with text and no tool call. (wait_for_actual_completion returns on the first
        'final' chat event, which is the agent's first tool call, before any tool has run.)
        `on_progress(note)` is called on every poll (an activity passes its heartbeat).
        `on_messages(new)` gets the messages added to the session since the previous poll (tool calls, tool results,
        assistant text), oldest first, so a caller can stream the agent's work as it happens. It may be async;
        an exception in it is logged and never stops the task.
        `result_marker`: the task asks for its result after this line. As soon as the marker shows up anywhere in
        the session (assistant text, or a tool call's arguments: agents sometimes "send" the result with the
        message tool and end the turn without a text reply) that text is the answer.
        `max_tool_calls`: the task's tool budget. Once the agent has made that many calls it is sent
        `wrap_up_message` once (e.g. "stop and answer now") and gets `wrap_up_grace` seconds more (never past
        `timeout`); still no answer -> error "no final answer after the tool budget ...". A verify run asked for at
        most 4 commands made 57 and timed out with nothing (2026-12-01, LOKI_TELEMETRY-DNA-A63D5CE9-R9).

        The task is masked first as the mission's purpose says (guardianhub.privacy); when that cannot be done it is
        not sent. `masked`: the caller has masked the personal data in it (and kept its own instructions as they are).

        Inside a mission's activity the session is noted in the ledger before the task is sent, the activity's
        heartbeat is sent on every poll, and nothing is left working: a session without an answer, of a cancelled
        activity or of a stopped mission is aborted (guardianhub.agents.openclaw_sessions).

        Returns {"ok", "session_key", "final_text", "tool_calls", "error"} (+ "budget_exhausted" when it was hit).
        """
        from guardianhub.agents import mission_stop, openclaw_sessions
        work = mission_stop.WORK.get()
        label = session_label or f"task_{uuid.uuid4().hex[:8]}"
        key = f"agent:{agent_id}:{label}"
        result: Dict[str, Any] = {"ok": False, "session_key": key, "final_text": "", "tool_calls": 0, "error": None}
        if not masked:
            try:
                message, wrap_up_message = await self._masked(message, wrap_up_message)
            except PrivacyUnavailable as e:
                result["error"] = f"the task was not sent, its personal data could not be masked: {str(e)[:200]}"
                logger.error(f"🔒 [OPENCLAW_HELD] {key}: {result['error']}")
                return result
        message = with_tool_ids(message)               # after masking: the ids are ours and stay as written
        if self.ws is None:
            registered = await self.register_self_with_gateway()
            if not (registered or {}).get("ok"):
                result["error"] = f"gateway handshake failed: {(registered or {}).get('error')}"
                return result
        # Noted before it is sent, and stopped or not is asked after it is noted: whoever stops the mission now finds
        # the session in the ledger, or we find the stop
        why: Optional[str] = "the step was cancelled"
        try:
            await openclaw_sessions.begin(self._call, work, key)
            await self._send_and_await(agent_id, key, message, result, work, timeout, poll_interval, on_progress,
                                       result_marker, on_messages, max_tool_calls=max_tool_calls,
                                       wrap_up_message=wrap_up_message, wrap_up_grace=wrap_up_grace)
            why = None if result["ok"] and not result.pop("unfinished", False) else str(result["error"] or "no answer")
            return result
        except Exception as e:
            why = f"{type(e).__name__}: {e}"
            raise
        finally:                                    # also when the activity is cancelled: the abort runs to its end
            await asyncio.shield(asyncio.ensure_future(openclaw_sessions.finish(self._call, work, key, why)))

    async def _send_and_await(self, agent_id: str, key: str, message: str, result: Dict[str, Any], work: Any,
                              timeout: float, poll_interval: float, on_progress: Any, result_marker: Optional[str],
                              on_messages: Any, **limits: Any) -> Dict[str, Any]:
        from guardianhub.agents import abilities
        try:
            await abilities.bind(self._call, key)
        except abilities.PolicyNotApplied as e:
            result["error"] = f"the task was not sent: {e}"
            logger.error(f"🔒 [OPENCLAW_HELD] {key}: {result['error']}")
            return result
        created = await self._call("sessions.create", {"key": key})
        if not created.get("ok"):
            result["error"] = f"sessions.create failed: {created.get('error')}"
            return result
        if await self._stopped(work, result, fresh=True):
            return result
        sent = await self._call("sessions.send", {"key": key, "message": message})
        if not sent.get("ok"):
            result["error"] = f"sessions.send failed: {sent.get('error')}"
            return result
        logger.info(f"🤖 [OPENCLAW_TASK] {key}: task sent ({len(message)} chars), waiting up to {int(timeout)}s")
        # Inside a mission, the run is recorded in the mission's Langfuse trace: turns (model, tokens) and tool calls
        from guardianhub.agents.observability import AgentRunTrace
        run_trace = AgentRunTrace(agent_id, key, message)
        try:
            return await self._await_agent_answer(key, result, timeout, poll_interval, on_progress, result_marker,
                                                  on_messages, run_trace, work=work, **limits)
        finally:
            run_trace.end(result)

    @staticmethod
    async def _stopped(work: Any, result: Dict[str, Any], fresh: bool = False) -> bool:
        """The mission this task is for was stopped (the reason becomes the result's error)."""
        if work is None:
            return False
        from guardianhub.agents.mission_stop import why_stopped
        for mission in work.missions or (work.session,):
            reason = await why_stopped(work.tenant, mission, fresh=fresh)
            if reason:
                result["error"] = f"the mission was stopped: {reason}"
                logger.info(f"🛑 [OPENCLAW_TASK] {result['session_key']}: {result['error']}")
                return True
        return False

    @staticmethod
    def _heartbeat(note: str) -> None:
        """Tell Temporal the activity lives; Temporal answers with a cancellation, if there is one."""
        try:
            from temporalio import activity
            if activity.in_activity():
                activity.heartbeat(note)
        except ImportError:
            pass

    async def _await_agent_answer(self, key: str, result: Dict[str, Any], timeout: float, poll_interval: float,
                                  on_progress: Any, result_marker: Optional[str], on_messages: Any,
                                  run_trace: Any, max_tool_calls: Optional[int] = None,
                                  wrap_up_message: Optional[str] = None, wrap_up_grace: float = 120.0,
                                  work: Any = None) -> Dict[str, Any]:
        from guardianhub.agents import mission_usage
        from guardianhub.agents.observability import MISSION
        deadline = time.monotonic() + timeout
        unchanged, last_seen, streamed = 0, None, 1      # message 0 is the task we sent
        wrapping_up = False
        reminded_at, prose = None, ""                     # the reply without the result line, and where we asked
        while time.monotonic() < deadline:
            await asyncio.sleep(poll_interval)
            self._heartbeat(f"{key}: waiting for its answer")
            if await self._stopped(work, result):
                return result
            history = await self._call("chat.history", {"sessionKey": key})
            messages = (history.get("payload") or {}).get("messages") or []
            if len(messages) > streamed:
                run_trace.record(messages[streamed:])
                await mission_usage.count_agent_turns(MISSION.get(), messages[streamed:])
            if on_messages and len(messages) > streamed:
                try:
                    pending = on_messages(messages[streamed:])
                    if asyncio.iscoroutine(pending):
                        await pending
                except Exception as e:      # streaming is best effort; the task carries on
                    logger.warning(f"⚠️ [OPENCLAW_TASK] {key}: on_messages failed: {e}")
            streamed = max(streamed, len(messages))
            # The agent's own rows only: OpenClaw's notices are neither its answer nor its last word
            messages = [m for m in messages if not self._is_openclaw_note(m)]
            # The agent gave up (the model returned nothing it could use): OpenClaw records the failure and the
            # session goes quiet. Waiting out the timeout only delayed the step by ~10 min (2026-11-23).
            failed = self._run_failure(messages)
            fingerprint = (len(messages), json.dumps(messages[-1], sort_keys=True, default=str)[:2000] if messages else "")
            unchanged = unchanged + 1 if fingerprint == last_seen else 0
            last_seen = fingerprint
            if failed is None and unchanged >= 3 and self._is_empty_final(messages[-1] if messages else {}):
                failed = "the agent's last reply was empty and the session went quiet"
            if failed is not None:
                result["error"] = f"agent run failed: {failed}"
                logger.warning(f"🛑 [OPENCLAW_TASK] {key}: {result['error']}")
                return result
            calls = sum(1 for m in messages for b in self._blocks(m) if b.get("type") == "toolCall")
            result["tool_calls"] = calls
            if on_progress:
                on_progress(f"{key}: {len(messages)} message(s), {calls} tool call(s)")
            if result_marker:
                found = self._find_marker(messages, result_marker)
                if found:
                    result.update(ok=True, final_text=found)
                    logger.info(f"🤖 [OPENCLAW_TASK] {key}: result found after {calls} tool call(s)")
                    return result
            last = messages[-1] if messages else {}
            blocks = self._blocks(last)
            text = "".join(b.get("text", "") for b in blocks if b.get("type") == "text").strip()
            if last.get("role") == "assistant" and text and not any(b.get("type") == "toolCall" for b in blocks):
                if result_marker and reminded_at is None:
                    # A reply without the result line is lost to the caller (UNPARSED). Long runs, and runs OpenClaw
                    # resumed with a bare "continue", forget the format asked for at the end of the task: aiops'
                    # 4C9B7DFD R1/R2 (21 Dec) wrote a prose report after 33 commands. Ask once for the line itself.
                    reminded_at, prose = len(messages), text
                    deadline = max(deadline, time.monotonic() + self.RESULT_REMINDER_GRACE_S)
                    sent = await self._call("sessions.send", {"key": key, "message": self.result_reminder(result_marker)})
                    logger.info(f"📝 [OPENCLAW_TASK] {key}: answered without {result_marker} after {calls} tool "
                                f"call(s), asked for it ({'sent' if sent.get('ok') else sent.get('error')})")
                    continue
                if reminded_at is not None and len(messages) <= reminded_at:
                    continue                                 # still the reply we asked about: wait for the next one
                result.update(ok=True, final_text=text)
                logger.info(f"🤖 [OPENCLAW_TASK] {key}: answered after {calls} tool call(s)")
                return result
            if max_tool_calls and calls >= max_tool_calls and not wrapping_up:
                # Over budget: ask once for the answer now, then wait a short grace for it
                wrapping_up = True
                result["budget_exhausted"] = True
                deadline = min(deadline, time.monotonic() + wrap_up_grace)
                if wrap_up_message:
                    sent = await self._call("sessions.send", {"key": key, "message": wrap_up_message})
                    logger.info(f"✋ [OPENCLAW_TASK] {key}: tool budget {max_tool_calls} reached ({calls} calls), "
                                f"asked to answer now ({'sent' if sent.get('ok') else sent.get('error')})")
        if prose:                                   # asked for the line and it never came: the reply as before
            result.update(ok=True, final_text=prose, unfinished=True)      # it may still be working on the line
            logger.info(f"🤖 [OPENCLAW_TASK] {key}: no {result_marker} after the reminder; the reply stands")
            return result
        if wrapping_up:
            result["error"] = (f"no final answer after the tool budget of {max_tool_calls} call(s) "
                               f"({result['tool_calls']} tool call(s) made)")
            logger.warning(f"⏱️ [OPENCLAW_TASK] {key}: {result['error']}")
            return result
        result["error"] = f"no final answer within {int(timeout)}s ({result['tool_calls']} tool call(s) made)"
        logger.warning(f"⏱️ [OPENCLAW_TASK] {key}: {result['error']}")
        return result

    async def execute_tool_via_agent(self, agent_id: str, tool_call_msg: str, session_id: str = None) -> Any:
        """
        Execute tool through agent session via WebSocket.
        Creates session, sends tool request, and listens for completion. The request is masked as the mission's
        purpose says; raises PrivacyUnavailable, and sends nothing, when it cannot be.
        """
        if isinstance(tool_call_msg, str):
            tool_call_msg, = await self._masked(tool_call_msg)
        active_session = session_id if session_id else f"run_{uuid.uuid4().hex[:6].upper()}"
        target_key = f"agent:{agent_id}:{active_session}"
        # target_key = f"agent:{agent_id}:main"

        # 🕵️ MCP-STYLE ENTRY LOG: Parse and display tool call details
        try:
            tool_payload = json.loads(tool_call_msg) if isinstance(tool_call_msg, str) else tool_call_msg
            tool_name = tool_payload.get("tool", "unknown")
            tool_args = tool_payload.get("args", {})
            logger.info(f"📥 [GATEWAY_MCP_TOOL_CALL] {tool_name} | Args: {tool_args}")
        except (json.JSONDecodeError, AttributeError):
            logger.info(f"📥 [MCP_TOOL_CALL] raw_msg | Content: {tool_call_msg}")

        logger.info(f"[TOOL] 🎯 Session-based execution via Gateway (agent: {agent_id})")

        # The mission's rules first (raises when they must be enforced and OpenClaw did not take them)
        from guardianhub.agents import abilities
        await abilities.bind(self._call, target_key)

        # Step 1: Create session
        create_id = str(uuid.uuid4())
        logger.info(f"[TOOL]   ├─ Creating session: {target_key}")
        await self.ws.send(json.dumps({
            "type": "req",
            "id": create_id,
            "method": "sessions.create",
            "params": {"key": target_key}
        }))

        create_resp = await self._wait_for_response(create_id)
        if not create_resp or not create_resp.get("ok"):
            logger.error(f"[TOOL]   ❌ Session creation failed: {create_resp}")
            return None
        logger.info(f"[TOOL]   ├─ Session initialized")

        # Step 2: Subscribe to messages
        await self.ws.send(json.dumps({
            "type": "req", "id": str(uuid.uuid4()),
            "method": "sessions.messages.subscribe", "params": {"key": target_key}
        }))

        # Step 3: Send tool invocation
        send_id = str(uuid.uuid4())
        logger.info(f"[TOOL]   ├─ Sending request (req_id: {send_id[:8]}...)")
        await self.ws.send(json.dumps({
            "type": "req", "id": send_id, "method": "sessions.send",
            "params": {"key": target_key, "message": with_tool_ids(tool_call_msg)}
        }))
        await self._wait_for_response(send_id)
        await self.wait_for_actual_completion(send_id)
        return active_session



async def main():
    """
    Test harness for Gateway Interrogator.
    Demonstrates agent session creation and tool execution.
    """
    logger.info("=" * 60)
    logger.info("[MAIN] 🚀 Gateway Interrogator Test Harness")
    logger.info("=" * 60)
    interrogator = GatewayInterrogatorSpark()

    try:
        # Phase 1: Establish connection
        logger.info("[MAIN] Phase 1: Establishing Gateway connection...")
        await interrogator.connect()
        await interrogator.register_self_with_gateway()
        logger.info("[MAIN] Phase 2: Creating session and calibrating agent context...")


        # 🎯 MISSION: UNIFIED BOOTSTRAP + AUDIT
        # We combine these to satisfy the Gateway's 'Bootstrap Pending' gate in one turn.

        sovereign_mission_12_A = (
                "Perform a DPDP audit on incident_servicenow.xlsx."
            )
        sovereign_mission_12_B = (
                "Audit successful. Now execute the remediation: 1. Mask the 5 identified PII columns in incident_servicenow.xlsx. 2. Perform a certified purge of the 17 stale records. 3. Generate the SHA-256 Certificate of Erasure. "
            )
        sovereign_mission_12_C = (
            "Perform a DPDP compliance audit on incident_servicenow.xlsx,"
            "then proceed to execute agent recommended DPDP recommendations."
            "Provide a formatted, detailed report file in .md format for Change Authorization.."
        )
        sovereign_mission_12 = (
            "Perform a DPDP compliance audit on Shawnkumartaxcalculation.xlsb,"
            "then proceed to execute agent recommended DPDP recommendations."
        )
        # 🎯 ADD THIS: Give the 70B Blackwell node time to settle
        logger.info("⏳ Neural Settle: Waiting 3s for Spark node stability...")
        await asyncio.sleep(3)

        # Now dispatch

        await interrogator.execute_tool_via_agent(agent_id="lexguard-compliance-service",tool_call_msg=sovereign_mission_12_C)

    except Exception as e:
        logger.exception(f"[MAIN] 💥 Test harness failed: {e}")
        raise
    finally:
        logger.info("[MAIN] Shutting down...")
        await interrogator.disconnect()
        logger.info("[MAIN] ✅ Test complete")




if __name__ == "__main__":
    # Force clear local agent memory/sessions for a clean slate
    # os.system("rm -rf ~/.openclaw/agents/lexguard-compliance-service/sessions/*")
    # os.system("rm -f ~/.openclaw/memory/lexguard-compliance-service.sqlite")
    asyncio.run(main())