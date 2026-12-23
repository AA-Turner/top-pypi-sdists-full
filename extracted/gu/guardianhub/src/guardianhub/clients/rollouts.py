"""
Was a service being rolled out when an error was logged?

    seen = await rollout_behind(line, at, "agents", "akshi")
    # {"expected": True,  "of": "gate/openclaw", "note": "logged 232 s after a rollout of gate/openclaw began ..."}
    # {"expected": False, ...}   a rollout is near, but it does not excuse the error: a good first question
    # None                       no rollout near it, or nobody could say

Why: 21-23 Dec 2026, 15 of 208 mission runs investigated a connection error that was only a deployment replacing the
pod at the other end. For a sentinel, before it starts a mission:

  expected      the line reads like a cut connection (log filter "interrupted") and was logged while the workload that
                logged it, or a service the line names, was being replaced. Nothing to investigate unless it goes on.
  not expected  another kind of error during a rollout (Presidio's 422s, 23 Dec: one replica kept the old version);
                any error soon after one; or a rollout that has not finished in time, which is a fault itself.

Only addresses count as names (service.namespace.svc, http://service.namespace, a cluster or pod IP): "near some
rollout" alone is true for one error in eight. Deployments only: a StatefulSet's or DaemonSet's update is not seen.

The queries are configuration (settings.rollouts.queries): $-placeholders, any source that speaks the Prometheus API.
"""
import datetime as dt
import re
import time
from string import Template
from typing import Any, Dict, List, NamedTuple, Optional, Sequence, Tuple

import httpx

from guardianhub.clients.log_reader import log_filter
from guardianhub.config.settings import DEFAULT_ROLLOUT_QUERIES, settings
from guardianhub.logging import get_logger

logger = get_logger(__name__)

STEP_S = 15
_SERVICE = re.compile(r"(?:(?<=://)|(?<=@)|\b)([a-z0-9][a-z0-9-]*)\.([a-z0-9][a-z0-9-]*)(?=\.svc\b)"
                      r"|(?<=://)([a-z0-9][a-z0-9-]*)\.([a-z0-9-]*[a-z][a-z0-9-]*)(?=[:/\s'\"]|$)")
_IP = re.compile(r"(?<![\d.])((?:10|172|192)\.\d{1,3}\.\d{1,3}\.\d{1,3})(?![\d.])")

Workload = Tuple[str, str]      # (namespace, deployment)


class Rollout(NamedTuple):
    namespace: str
    workload: str
    began: float                # epoch seconds
    ended: Optional[float]      # every replica available again; None: not yet

    @property
    def of(self) -> str:
        return f"{self.namespace}/{self.workload}"


def _clock(ts: float) -> str:
    return f"{dt.datetime.fromtimestamp(ts, dt.timezone.utc):%H:%M:%S}"


class RolloutReader:
    """Reads rollouts through the Prometheus API. Raises when the source cannot answer: "none" means it looked."""

    def __init__(self, timeout: float = 10.0, url: Optional[str] = None):
        self.timeout, self.url = timeout, url

    async def _ask(self, name: str, at: float, start: Optional[float] = None, **values: str) -> List[Dict[str, Any]]:
        query = Template({**DEFAULT_ROLLOUT_QUERIES, **(settings.rollouts.queries or {})}[name]).substitute(values)
        base = str(self.url or settings.endpoints.get("PROMETHEUS_URL") or settings.rollouts.url).rstrip("/")
        path, when = (("query", {"time": at}) if start is None
                      else ("query_range", {"start": start, "end": max(at, start), "step": STEP_S}))
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(f"{base}/api/v1/{path}", params={"query": query, **when})
            resp.raise_for_status()
            return (resp.json().get("data") or {}).get("result") or []

    async def behind(self, namespace: str, service: str, at: float) -> List[Workload]:
        """The deployments that served a Service around that time; its own name when no address is known."""
        ips = sorted({r["metric"].get("ip", "") for r in await self._ask("addresses", at, namespace=namespace,
                                                                         service=service)} - {""})
        found = await self._owners(at, ips)
        return found or [(namespace, re.sub(r"-(service|svc|headless)$", "", service))]

    async def at_address(self, ip: str, at: float) -> List[Workload]:
        """The deployments behind a Service's cluster IP, or the one whose pod had this address."""
        for r in await self._ask("cluster_ip", at, ip=ip):
            return await self.behind(r["metric"].get("namespace", ""), r["metric"].get("service", ""), at)
        return await self._owners(at, [ip])

    async def _owners(self, at: float, ips: Sequence[str]) -> List[Workload]:
        if not ips:
            return []
        pods = await self._ask("pods", at, ips="|".join(re.escape(ip).replace("\\", "\\\\") for ip in ips))
        # a ReplicaSet is named <deployment>-<hash>
        return list(dict.fromkeys((p["metric"].get("namespace", ""), p["metric"].get("created_by_name", "").rsplit("-", 1)[0])
                                  for p in pods if "-" in p["metric"].get("created_by_name", "")))

    async def rollouts(self, namespace: str, workload: str, start: float, end: float) -> List[Rollout]:
        """The deployment's rollouts that began in this time, newest first, as known at `end`."""
        window = f"{max(60, int(end - start))}s"
        made = await self._ask("created", end, namespace=namespace, workload=re.escape(workload).replace("\\", "\\\\"),
                               window=window)
        starts = sorted({float(r["value"][1]) for r in made if start <= float(r["value"][1]) <= end})
        if not starts:
            return []
        series = await self._ask("unavailable", end, start=starts[0] - STEP_S, namespace=namespace, workload=workload)
        samples = sorted((float(t), float(v)) for r in series for t, v in r.get("values") or [])
        out = []
        for i, began in enumerate(starts):
            until = starts[i + 1] if i + 1 < len(starts) else None      # the next rollout takes over
            out.append(Rollout(namespace, workload, began, _ended(began, until, samples, end)))
        return out[::-1]


def _ended(began: float, until: Optional[float], samples: List[Tuple[float, float]], now: float) -> Optional[float]:
    """When every replica was available again. The metric is sampled, so it shows a rollout up to a minute late, and a
    quick one not at all."""
    seen_down = False
    for t, down in samples:
        if t < began or (until and t >= until):
            continue
        if down > 0:
            seen_down = True
        elif seen_down or t >= began + 60:
            return t
    return until        # None for the newest one: still going on, or its samples are missing


def addresses_in(text: str, limit: int = 4) -> Tuple[List[Workload], List[str]]:
    """([(namespace, service)], [ip]) that a line names."""
    services = [(m.group(2) or m.group(4), m.group(1) or m.group(3)) for m in _SERVICE.finditer(text or "")]
    return list(dict.fromkeys(services))[:limit], list(dict.fromkeys(_IP.findall(text or "")))[:limit]


def judge(text: str, at: float, rollouts: Sequence[Rollout], now: float) -> Optional[Dict[str, Any]]:
    """What the rollouts say about an error logged at `at` (see the module's description)."""
    cfg = settings.rollouts
    cut_off = re.search(log_filter("interrupted"), text or "") is not None
    near: List[Tuple[bool, float, Dict[str, Any]]] = []
    for r in rollouts:
        after = at - r.began
        if after < -5:                          # it began later (5 s: clocks differ)
            continue
        slow = (r.ended or now) - r.began > cfg.max_minutes * 60
        during = at <= (r.ended if r.ended else now) + cfg.grace_s
        expected = during and cut_off and after <= cfg.max_minutes * 60 and not (slow and not r.ended)
        if not during and at - r.ended > cfg.after_minutes * 60:
            continue
        note = f"logged {max(0, int(after))} s after a rollout of {r.of} began ({_clock(r.began)}; " + (
            f"ready at {_clock(r.ended)})" if r.ended else
            f"NOT FINISHED after {int((now - r.began) / 60)} min)" if slow else "still going on)")
        near.append((expected, r.began, {
            "expected": expected, "of": r.of, "note": note, "began": _iso(r.began),
            "ended": _iso(r.ended) if r.ended else None, "during": during, "unfinished": bool(slow and not r.ended)}))
    return max(near, key=lambda n: n[:2])[2] if near else None


def _iso(ts: float) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(timespec="seconds")


async def rollout_behind(text: str, at: float, namespace: Optional[str], workload: Optional[str], *,
                         now: Optional[float] = None, reader: Optional[RolloutReader] = None) -> Optional[Dict[str, Any]]:
    """The rollout an error logged at `at` (epoch seconds) belongs to, of the workload that logged it or of a service
    it names. Never raises: a source that cannot answer is logged, and None, so the caller goes on as without it."""
    if not settings.rollouts.enabled:
        return None
    now = now if now is not None else time.time()
    reader = reader or RolloutReader()
    try:
        who: List[Workload] = [(namespace, workload)] if namespace and workload else []
        services, ips = addresses_in(text)
        for ns, name in services:
            who += await reader.behind(ns, name, at)
        for ip in ips:
            who += await reader.at_address(ip, at)
        start = at - (settings.rollouts.max_minutes + settings.rollouts.after_minutes) * 60
        found = [r for ns, name in dict.fromkeys(who) for r in await reader.rollouts(ns, name, start, now)]
        return judge(text, at, found, now)
    except Exception as e:
        logger.warning(f"⚠️ [ROLLOUTS] {namespace}/{workload}: not read ({type(e).__name__}: {str(e)[:200]})")
        return None
