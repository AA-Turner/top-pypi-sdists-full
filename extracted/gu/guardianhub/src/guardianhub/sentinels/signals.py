"""
Signals into Sutram: a sentinel sends what it found, Sutram saves it and answers, and everything after that (whose kind of
work it is, whether it is new, which mission) happens behind Sutram's front door. Plan: one-way-into-sutram-2027-01-02.md.

    sentinel    the last step of its pipeline, send_signals (spec.py: "deliver_to": "sutram"), posts the round's records
    Sutram      POST /api/v1/signals saves them, has Dhruv resolve them, and starts the missions (starting.start_missions)
    registry    keeps each signal and what came of it (/signals)

A round is one Temporal run, so the step tried again sends the same batch, which Sutram saves once.
"""
from typing import Any, Dict, List, Optional

import httpx

from guardianhub import get_logger
from guardianhub.sentinels.envelope import signal_view

logger = get_logger(__name__)
NOT_RECORDS = ("attained", "status", "step_id", "summary_narrative")
CONTEXT = ("template_id", "trace_id", "global_context_frame", "dna_expectation_contract", "agent_name", "callback_url",
           "sutram_base_url")
# What a mission's start came to (starting.start_missions) -> the signal's state. RECEIVED: nothing started, try again
STATE_OF = {"IGNITED": "STARTED", "HIBERNATING": "STARTED", "STARTED": "STARTED", "WAITING": "STARTED", "IN_FLIGHT": "STARTED",
            "TIMED_OUT": "STARTED", "ALREADY_ACTIVE": "SIGHTING", "CONSOLIDATED": "SIGHTING", "REPLAYED_LINE": "DUPLICATE",
            "DUPLICATE_SIGNAL": "DUPLICATE", "DURING_ROLLOUT": "HELD", "STOPPED": "HELD", "DEFERRED": "RECEIVED"}


class NotSaved(RuntimeError):
    """Sutram did not take the signals. Its own kind of error: the sentinels' workflows never try an HTTPStatusError again."""


def records_of(data: Any) -> Dict[str, Dict[str, Any]]:
    """The records of a step's output, as Dhruv's steps read them."""
    return {str(k): v for k, v in (data or {}).items() if isinstance(v, dict) and k not in NOT_RECORDS} \
        if isinstance(data, dict) else {}


def batch_of(run: str, sentinel: str, records: Dict[str, Dict[str, Any]], context: Dict[str, Any]) -> Dict[str, Any]:
    """The body of POST /api/v1/signals."""
    signals = []
    for key, record in records.items():
        view = signal_view(record)
        signals.append({"entity_key": key, "reference": view.get("reference"), "subject": view.get("subject"),
                        "purpose_code": view.get("purpose_code"), "payload": record})
    return {"batch_id": run, "sentinel": sentinel, "context": context, "signals": signals}


def context_of(board: Dict[str, Any], request: Dict[str, Any], action_input: Dict[str, Any], agent: Optional[str] = None) -> Dict[str, Any]:
    """What a round's signals have in common: the parts of its board and request that lineage, DNA and start read."""
    meta = {**(request.get("metadata") or {}), **(board.get("metadata") or {})}
    out = {**{k: board.get(k) or request.get(k) for k in CONTEXT}, "agent_name": request.get("agent_name") or agent}
    return {**{k: v for k, v in out.items() if v}, "session_id": board.get("session_id") or request.get("session_id"),
            **({"source_user": action_input["source_user"]} if action_input.get("source_user") is not None else {}),
            **({"declared_dna": dna} if isinstance(dna := action_input.get("declared_dna") or meta.get("declared_dna"), dict) else {})}


async def send(tenant_id: str, batch: Dict[str, Any], *, base_url: Optional[str] = None,
               client: Optional[httpx.AsyncClient] = None) -> Dict[str, Any]:
    """Sutram's answer once the signals are saved. Raises when they are not: the step is tried again."""
    from guardianhub.agents.auth import agent_auth_headers
    from guardianhub.config.settings import settings
    base = (base_url or settings.endpoints.get("SUTRAM_BASE_URL") or
            "http://sutram-ai-host-service.yantram-core.svc.cluster.local:8001").rstrip("/")
    own = client is None
    client = client or httpx.AsyncClient(timeout=45.0)       # under the step's one-minute heartbeat
    try:
        r = await client.post(f"{base}/api/v1/signals", json=batch,
                              headers={"X-Tenant-ID": str(tenant_id), **agent_auth_headers()})
        r.raise_for_status()
        return r.json()
    except httpx.HTTPError as e:
        raise NotSaved(f"Sutram did not save the signals of {batch.get('batch_id')}: {type(e).__name__}: {str(e)[:200]}") from e
    finally:
        if own:
            await client.aclose()


class SignalStore:
    """The signals in tool-registry (/signals), for Sutram and Dhruv."""

    def __init__(self, tenant_id: str, client: Optional[httpx.AsyncClient] = None):
        self.tenant_id, self._client = tenant_id, client

    async def _ask(self, method: str, path: str, body: Any = None) -> Dict[str, Any]:
        from guardianhub.agents.auth import platform_service_key
        from guardianhub.agents.result_views import _headers, _registry_url
        headers = _headers(self.tenant_id)
        if "X-Agent-Key" not in headers and (key := platform_service_key()):
            headers["X-Service-Key"] = key
        client = self._client or httpx.AsyncClient(timeout=60.0)
        try:
            r = await client.request(method, f"{_registry_url(None)}/signals{path}", json=body, headers=headers)
            r.raise_for_status()
            return r.json()
        finally:
            if self._client is None:
                await client.aclose()

    async def save(self, batch: Dict[str, Any]) -> Dict[str, Any]:
        return await self._ask("POST", "/batches", batch)

    async def take(self, batch_id: str) -> Dict[str, Any]:
        return await self._ask("POST", f"/batches/{batch_id}/take")

    async def give_back(self, batch_id: str) -> None:
        await self._ask("POST", f"/batches/{batch_id}/give-back")

    async def to_resolve(self, batch_id: str) -> Dict[str, Dict[str, Any]]:
        return (await self._ask("GET", f"/batches/{batch_id}"))["signals"]

    async def claim(self, batch_id: str, keys: List[str]) -> Dict[str, Any]:
        return await self._ask("POST", f"/batches/{batch_id}/claim", {"keys": keys})

    async def settle(self, batch_id: str, results: Dict[str, Dict[str, Any]]) -> None:
        if results:
            await self._ask("POST", f"/batches/{batch_id}/settle", {"results": results})

    async def recover(self) -> List[str]:
        return (await self._ask("POST", "/recover"))["batches"]


def results_of(resolved: Dict[str, Any], started: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """What came of each signal, as the registry keeps it: from Dhruv's answer and start_missions' outcomes."""
    outcomes, out = started.get("outcomes") or {}, {}
    for key, entry in resolved.items():
        status, o = entry.get("resolution_status"), outcomes.get(key)
        line = {"lineage_key": entry.get("pure_lineage_key"), "template_id": (entry.get("dna_blueprint") or {}).get("template_id")}
        if status == "NEEDS_CHOICE":
            out[key] = {**line, "state": "NEEDS_CHOICE", "reason": entry.get("reason"), "choice": entry.get("choice")}
        elif status == "SUPPRESSED_LOW_CONFIDENCE":
            out[key] = {"state": "HELD", "reason": f"the classifier was not sure enough ({entry.get('confidence')})"}
        elif o:
            out[key] = {**line, "state": STATE_OF.get(o["outcome"], "FAILED"), "mission_session": o.get("session_id"),
                        "reason": f"{o['outcome'].lower()}: {o['detail']}" if o.get("detail") else o["outcome"].lower()}
        else:
            out[key] = {**line, "state": "FAILED", "reason": entry.get("error") or "nothing was decided for it"}
    return out
