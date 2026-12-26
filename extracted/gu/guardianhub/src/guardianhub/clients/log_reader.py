"""
Reading a workload's logs, whatever stores them.

    reader = get_log_reader()                        # settings.logs.source ("loki")
    lines  = await reader.lines("shop", "cart", start, end, contains=["refused"], excluding=[log_filter("narration")])
    seen   = await reader.count("shop", "cart", start, end)

Callers say what they want in plain terms: literal texts, regular expressions, a time range in epoch seconds. No query
language leaves this module, so an agent works the same on Loki, Datadog or New Relic. What counts as an error or as
noise is configuration too: settings.logs.filters, by name (log_filter), overridden with GH_LOGS__FILTERS__<NAME>.
Patterns must be plain enough for Python and RE2 alike: no lookarounds or backreferences.

A new source is a LogReader subclass and one register_log_reader() call. Only Loki exists today.
"""
import re
import time
from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, List, NamedTuple, Optional, Sequence, Union

import httpx

from guardianhub.config.settings import DEFAULT_LOG_FILTERS, settings


class LogLine(NamedTuple):
    at: float           # epoch seconds
    instance: str       # the pod, host or container that logged it
    text: str
    namespace: str = ""


def log_filter(name: str) -> str:
    """A named pattern (settings.logs.filters over the defaults)."""
    # GH_LOGS__FILTERS__ERROR replaces the whole dict in pydantic-settings, so merge over the defaults here
    filters = {**DEFAULT_LOG_FILTERS, **{str(k).lower(): v for k, v in (settings.logs.filters or {}).items()}}
    if name not in filters:
        raise KeyError(f"no log filter named '{name}' (settings.logs.filters has {', '.join(sorted(filters))})")
    return filters[name]


class LogReader(ABC):
    """namespace: a name, or names where * matches any text ("team-*"). workload: every instance whose name starts
    with it; None = all. Both methods raise when the source cannot answer: "no lines" always means it looked."""
    source = ""

    def __init__(self, timeout: float = 10.0, url: Optional[str] = None):
        self.timeout, self.url = timeout, url

    @abstractmethod
    async def lines(self, namespace: Union[str, Sequence[str]], workload: Optional[str], start: float, end: float, *,
                    contains: Sequence[str] = (), matching: Sequence[str] = (), excluding: Sequence[str] = (),
                    limit: int = 100, newest_first: bool = True) -> List[LogLine]:
        """Lines that hold every text in `contains`, match every regex in `matching` and none in `excluding`. When
        there are more than `limit`, the newest are kept (newest_first) or the oldest."""

    @abstractmethod
    async def count(self, namespace: Union[str, Sequence[str]], workload: Optional[str], start: float, end: float) -> int:
        """How many lines were logged: whether the source saw the workload at all."""

    @abstractmethod
    def search_command(self, text: str, hours: int, namespace: Union[str, Sequence[str]] = "*",
                       excluding: Sequence[str] = ()) -> str:
        """A shell command that counts lines holding `text` per workload, for an agent that searches by itself."""


def _quoted(text: str) -> str:
    """A LogQL string: raw in backticks, so a regex keeps its backslashes (an invalid escape is an HTTP 400)."""
    if "`" not in text:
        return f"`{text}`"
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


class LokiReader(LogReader):
    source = "loki"

    def _base(self) -> str:
        return str(self.url or settings.endpoints.get("LOKI_URL")
                   or "http://loki-service.yantram-obs.svc.cluster.local:3100").rstrip("/")

    @staticmethod
    def _selector(namespace: Union[str, Sequence[str]], workload: Optional[str]) -> str:
        names = [namespace] if isinstance(namespace, str) else list(namespace)
        if len(names) == 1 and "*" not in names[0]:
            ns = f"namespace={_quoted(names[0])}"
        else:
            ns = "namespace=~" + _quoted("|".join(re.escape(n).replace(r"\*", ".*") for n in names))
        return "{" + ns + (f", pod=~{_quoted(re.escape(workload) + '.*')}" if workload else "") + "}"

    @staticmethod
    def _filters(contains: Sequence[str], matching: Sequence[str], excluding: Sequence[str]) -> str:
        return "".join([f" |= {_quoted(t)}" for t in contains] + [f" |~ {_quoted(p)}" for p in matching]
                       + [f" !~ {_quoted(p)}" for p in excluding])

    async def _get(self, path: str, params: Dict[str, Any]) -> List[Dict[str, Any]]:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.get(f"{self._base()}/loki/api/v1/{path}", params=params)
            resp.raise_for_status()
            return (resp.json().get("data") or {}).get("result") or []

    async def lines(self, namespace, workload, start, end, *, contains=(), matching=(), excluding=(), limit=100,
                    newest_first=True) -> List[LogLine]:
        streams = await self._get("query_range", {
            "query": self._selector(namespace, workload) + self._filters(contains, matching, excluding),
            "start": str(int(start * 1e9)), "end": str(int(end * 1e9)), "limit": limit,
            "direction": "BACKWARD" if newest_first else "FORWARD"})
        out = [LogLine(int(v[0]) / 1e9, (s.get("stream") or {}).get("pod", ""), v[1],
                       (s.get("stream") or {}).get("namespace", ""))
               for s in streams for v in s.get("values") or [] if len(v) > 1]
        return sorted(out, key=lambda l: l.at, reverse=newest_first)

    async def count(self, namespace, workload, start, end) -> int:
        window = max(1, int(end - start))
        result = await self._get("query", {
            "query": f"sum(count_over_time({self._selector(namespace, workload)}[{window}s]))",
            "time": str(int(end * 1e9))})
        return sum(int(float((r.get("value") or [0, "0"])[1])) for r in result)

    def search_command(self, text, hours, namespace="*", excluding=()) -> str:
        # inside a single-quoted shell argument, so double-quoted LogQL strings
        def dq(s: str) -> str:
            return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'
        names = [namespace] if isinstance(namespace, str) else list(namespace)
        ns = dq("|".join(n.replace("*", ".*") for n in names))
        drop = "".join(f" !~ {dq(p)}" for p in excluding)
        return (f"curl -sG {self._base()}/loki/api/v1/query --data-urlencode\n"
                f"  'query=sum by (namespace, pod) (count_over_time({{namespace=~{ns}}} |= {dq(text)}{drop} [{hours}h]))'")


_READERS: Dict[str, Callable[..., LogReader]] = {"loki": LokiReader}


def register_log_reader(source: str, reader: Callable[..., LogReader]) -> None:
    _READERS[source.lower()] = reader


def get_log_reader(source: Optional[str] = None, timeout: float = 10.0, url: Optional[str] = None) -> LogReader:
    name = str(source or settings.logs.source).lower()
    if name not in _READERS:
        raise ValueError(f"no log reader for '{name}' (settings.logs.source); available: {', '.join(sorted(_READERS))}")
    return _READERS[name](timeout=timeout, url=url)


async def recent_errors(namespace: str, workload: str, minutes: float = 15, limit: int = 30,
                        reader: Optional[LogReader] = None) -> List[LogLine]:
    """The workload's own error lines of the last minutes, newest first, without lines that only quote an error."""
    now = time.time()
    return await (reader or get_log_reader()).lines(
        namespace, workload, now - minutes * 60, now, matching=[log_filter("error")],
        excluding=[log_filter("narration")], limit=limit)


_REGISTERED_READER_EXPORTS = frozenset({
    "AssignmentRefusedError",
    "CapabilityMapping",
    "LOKI_DATA_DEFINITION",
    "LOKI_MAPPINGS",
    "LOKI_OPERATIONS",
    "LogReadError",
    "OperationSpec",
    "RegisteredLogReader",
    "clear_registered_reader_cache",
    "resolve_registered_log_reader",
})


def __getattr__(name: str):
    if name in _REGISTERED_READER_EXPORTS:
        from guardianhub.clients import registered_log_reader as _reg
        return getattr(_reg, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
