"""
"Test connection" for a tenant's OpenClaw: does it work with us, part by part, in words for the person who connects it.

    await check(gateway, agents) -> [{"part", "ok": True | False | None, "says"}]      None: could not be looked at
    await check_connection(tenant, body, agents)       the same, from the connection: endpoint_url, settings, credentials

    address   it answers, and its certificate is one we accept
    token     it takes the token
    device    its owner approved our device key (`openclaw devices approve` on their side)
    agents    the agents that work for this tenant exist there, under the same names
    prompts   their files are the version in the tenant's Langfuse project. An agent writes them itself before its task
    rules     our policy plugin is there: without it a mission whose rules are enforced is not sent

It signs in once and reads. It changes nothing, except that a device the gateway does not know yet appears there as a
request to approve, as OpenClaw does for every new device.
"""
import asyncio
import ssl
from typing import Any, Dict, Iterable, List, Mapping, Optional, Tuple

from guardianhub import get_logger
from guardianhub.clients.openclaw_gateways import Gateway, gateway_from

logger = get_logger(__name__)

PARTS = ("address", "token", "device", "agents", "prompts", "rules")
OPEN_TIMEOUT_S = 8.0
LIMIT_S = 45.0
PROBE = "agent:connection-check:none"           # a session that does not exist: nothing is ever recorded for it


def _refusal(error: Any) -> Tuple[str, str]:
    """(the part that is at fault, what to say) for a sign-in OpenClaw refused."""
    error = error if isinstance(error, dict) else {"message": str(error or "no answer")}
    details = error.get("details") if isinstance(error.get("details"), dict) else {}
    code, text = str(details.get("code") or error.get("code") or ""), str(error.get("message") or "")
    if "PAIR" in code or "pairing" in text.lower():
        return "device", "waits for approval: its owner approves it with `openclaw devices approve`"
    if "TOKEN" in code or "PASSWORD" in code or "unauthorized" in text.lower():
        return "token", "refused: it is not this gateway's token"
    return "device", f"refused: {text[:160]}"


def _no_connection(error: Exception) -> Tuple[str, str]:
    if isinstance(error, ssl.SSLCertVerificationError):
        return "address", f"its certificate is not accepted: {error.verify_message}. A private authority's certificate goes on the connection"
    response = getattr(error, "response", None)
    status = getattr(response, "status_code", None)
    if status is not None:
        body = bytes(getattr(response, "body", None) or b"").decode("utf-8", "replace")
        if "proxy_attribution_required" in body:
            return "address", "the proxy in front of it is not one it trusts (gateway.trustedProxies there)"
        return ("token" if status == 401 else "address"), f"it answers HTTP {status} instead of opening a connection"
    if isinstance(error, (TimeoutError, asyncio.TimeoutError)):
        return "address", "no answer in time"
    return "address", f"not reached ({type(error).__name__})"


async def _prompts(call: Any, tenant: Optional[str], agents: Iterable[str]) -> Tuple[Optional[bool], str]:
    from guardianhub.agents import openclaw_prompts
    same, other, no_source = 0, [], []
    for agent in agents:
        try:
            live, answered = await asyncio.to_thread(openclaw_prompts._live, tenant, agent)
        except Exception:
            live, answered = {}, False
        if not answered:
            return None, "not compared: the tenant's Langfuse did not answer"
        if not live:
            no_source.append(agent)
        for aspect, text in live.items():
            got = ((await call("agents.files.get", {"agentId": agent, "name": f"{aspect}.md"}) or {}).get("payload") or {})
            if (got.get("file") or {}).get("content") == text:
                same += 1
            else:
                other.append(agent)
    if not same and not other and not no_source:
        return None, "no agent to compare"
    behind = list(dict.fromkeys(other))
    says = f"{same} files are the version in Langfuse"
    if behind:
        says += f"; not yet for {', '.join(behind)}, which write theirs before their next task"
    if no_source:
        says += f"; Langfuse has none for {', '.join(no_source)}, which bring their own copy"
    return True, says


async def check_connection(tenant: str, body: Mapping[str, Any], agents: Optional[Iterable[str]] = ()) -> List[Dict[str, Any]]:
    try:
        gateway = await gateway_from(tenant, body)
    except Exception as e:                      # no address, no keys, a certificate nobody can read, Consul away
        return [{"part": p, "ok": False if p == "address" else None, "says": str(e)[:300] if p == "address" else "not looked at"}
                for p in PARTS]
    return await check(gateway, agents)


async def check(gateway: Gateway, agents: Optional[Iterable[str]] = ()) -> List[Dict[str, Any]]:
    """`agents`: those that need to be there; None: not known."""
    from guardianhub.agents.policy_records import REPORT
    from guardianhub.clients import gateway_interrogator_spark as spark
    found: Dict[str, Dict[str, Any]] = {}

    def say(part: str, ok: Optional[bool], text: str) -> None:
        found[part] = {"part": part, "ok": ok, "says": text}

    def failed(part: str, text: str) -> None:
        for before in PARTS[:PARTS.index(part)]:
            found.setdefault(before, {"part": before, "ok": True, "says": "accepted" if before != "address" else "reached"})
        say(part, False, text)

    async def look() -> None:
        client = spark.GatewayInterrogatorSpark(gateway.tenant)
        try:
            try:
                client.ws = await spark.connect_gateway_ws(gateway.headers(), attempts=1, open_timeout=OPEN_TIMEOUT_S,
                                                           urls=gateway.ws_urls, ssl=gateway.ssl_context())
            except Exception as e:
                return failed(*_no_connection(e))
            client.gateway = gateway
            answer = await client.register_self_with_gateway()
            if not (answer or {}).get("ok"):
                return failed(*_refusal((answer or {}).get("error")))
            say("address", True, "reached")
            say("token", True, "accepted")
            say("device", True, "approved")
            listed = (await client._call("agents.list", {}) or {}).get("payload") or {}
            there = {str(a.get("id")) for a in listed.get("agents") or [] if isinstance(a, dict)}
            wanted = list(dict.fromkeys(agents or []))
            missing = [a for a in wanted if a not in there]
            say("agents", not missing if wanted else None, f"{len(there)} there; which ones this tenant needs is not known" if agents is None else
                "none works for this tenant yet" if not wanted else
                f"not there: {', '.join(missing)}" if missing else f"all {len(wanted)} are there")
            say("prompts", *await _prompts(client._call, gateway.tenant, [a for a in wanted if a in there]))
            plugin = await client._call(REPORT, {"sessionKey": PROBE}) or {}
            about = plugin.get("payload") or {}
            say("rules", bool(plugin.get("ok")), f"our plugin {about.get('version')} is there"
                if plugin.get("ok") else "our policy plugin is not there, or older than 0.8.0")
        finally:
            await client.disconnect()
    try:
        await asyncio.wait_for(look(), LIMIT_S)
    except Exception as e:
        logger.warning(f"⚠️ [OPENCLAW_CHECK] {gateway.tenant}: stopped: {type(e).__name__}: {str(e)[:160]}")
        for part in PARTS:
            found.setdefault(part, {"part": part, "ok": None, "says": f"not looked at, the test stopped ({type(e).__name__})"})
    return [found.get(p) or {"part": p, "ok": None, "says": "not looked at"} for p in PARTS]


def works(found: Iterable[Dict[str, Any]]) -> bool:
    """A mission can be sent: reached, signed in and with its agents. Missing prompts are written, and missing rules
    hold only the missions whose rules are enforced."""
    return all(f["ok"] is not False for f in found if f["part"] in ("address", "token", "device", "agents"))


def in_words(found: Iterable[Dict[str, Any]]) -> str:
    return "\n".join(f"{f['part'].capitalize()}: {f['says']}" for f in found)
