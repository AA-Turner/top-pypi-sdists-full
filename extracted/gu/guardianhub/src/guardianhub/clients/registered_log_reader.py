"""
Generic data-driven LogReader backed by concrete tool operations and capability mappings.

Step 3 of integrations-as-tools:
- Fixed safe filters & simple template blocks ({% if %}, {% for %}, {{var | filter}}) — no eval or scripts.
- Validates JSON reply shape (catches HTTP 200 HTML hibernation pages as LogReadError).
- Client-side post-filtering for capabilities omitted from `supports`, tracking limit truncation.
- Hand-out resolution via tool-registry with in-memory TTL cache and built-in Loki fallback when unreachable.
"""
from __future__ import annotations

import base64
import datetime as dt
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Tuple, Union

import httpx

from guardianhub.clients.log_reader import LogLine, LogReader, LokiReader, _quoted
from guardianhub.config.settings import settings


class LogReadError(RuntimeError):
    """Raised when a log source cannot be read, refuses an assignment, or returns a non-JSON/unmapped reply."""


class AssignmentRefusedError(LogReadError):
    """Raised when tool-registry explicitly refuses a capability assignment (e.g. disabled / not_assigned)."""

    def __init__(self, tenant_id: str, capability: str, reason: str, message: str):
        self.tenant_id = tenant_id
        self.capability = capability
        self.reason = reason
        self.refusal_message = message
        super().__init__(
            f"Tool assignment refused for tenant '{tenant_id}' (capability='{capability}', reason='{reason}'): {message}"
        )


@dataclass(frozen=True)
class OperationSpec:
    operation_id: str
    method: str
    path: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "OperationSpec":
        return cls(
            operation_id=str(data["operation_id"]),
            method=str(data.get("method", "GET")).upper(),
            path=str(data["path"]),
        )


@dataclass(frozen=True)
class CapabilityMapping:
    capability: str
    operation: str
    request: Dict[str, Any]
    reply: Dict[str, Any]
    supports: Tuple[str, ...] = ("contains", "matching", "excluding")

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CapabilityMapping":
        raw_supports = data.get("supports")
        if raw_supports is None:
            supports: Tuple[str, ...] = ("contains", "matching", "excluding")
        else:
            supports = tuple(str(s) for s in raw_supports)
        return cls(
            capability=str(data["capability"]),
            operation=str(data["operation"]),
            request=dict(data.get("request") or {}),
            reply=dict(data.get("reply") or {}),
            supports=supports,
        )


# ── Safe fixed filters (no arbitrary code) ──────────────────────────────────────────────────────────────────────────

def _filter_quote(val: Any) -> str:
    return _quoted(str(val))


def _filter_dq(val: Any) -> str:
    s = str(val)
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _filter_regex(val: Any) -> str:
    return re.escape(str(val))


def _filter_glob_regex(val: Any) -> str:
    items = [val] if isinstance(val, str) else list(val)
    return "|".join(re.escape(str(n)).replace(r"\*", ".*") for n in items)


def _filter_epoch_ns(val: Any) -> str:
    return str(int(float(val) * 1e9))


def _filter_iso(val: Any) -> str:
    return dt.datetime.fromtimestamp(float(val), tz=dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _filter_snow_time(val: Any) -> str:
    return dt.datetime.fromtimestamp(float(val), tz=dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


_REQUEST_FILTERS: Dict[str, Callable[[Any], str]] = {
    "quote": _filter_quote,
    "dq": _filter_dq,
    "regex": _filter_regex,
    "glob_regex": _filter_glob_regex,
    "epoch_ns": _filter_epoch_ns,
    "iso": _filter_iso,
    "snow_time": _filter_snow_time,
}

_FOR_BLOCK_RE = re.compile(
    r"\{%\s*for\s+([a-zA-Z_][a-zA-Z0-9_]*)\s+in\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*%\}(.*?)\{%\s*endfor\s*%\}",
    re.DOTALL,
)
_IF_BLOCK_RE = re.compile(
    r"\{%\s*if\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*%\}(.*?)(?:\{%\s*else\s*%\}(.*?))?\{%\s*endif\s*%\}",
    re.DOTALL,
)
_VAR_TOKEN_RE = re.compile(
    r"\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)(?:\s*\|\s*([a-zA-Z_][a-zA-Z0-9_]*))?\s*\}\}"
)


def _render_vars(text: str, ctx: Mapping[str, Any]) -> str:
    def _sub(match: re.Match[str]) -> str:
        var_name, filt_name = match.group(1), match.group(2)
        if var_name not in ctx:
            raise ValueError(f"unknown mapping template variable '{var_name}'")
        val = ctx[var_name]
        if val is None:
            return ""
        if filt_name:
            if filt_name not in _REQUEST_FILTERS:
                raise ValueError(f"unsupported mapping filter '{filt_name}'")
            return _REQUEST_FILTERS[filt_name](val)
        return str(val)

    return _VAR_TOKEN_RE.sub(_sub, text)


def render_mapping_value(template: Any, ctx: Mapping[str, Any]) -> Any:
    """Safely renders {% for %}, {% if %}/%{% else %}, and {{var | filter}} without eval or Jinja sandbox escapes."""
    if isinstance(template, dict):
        return {k: render_mapping_value(v, ctx) for k, v in template.items()}
    if isinstance(template, list):
        return [render_mapping_value(v, ctx) for v in template]
    if not isinstance(template, str):
        return template

    def _expand_for(match: re.Match[str]) -> str:
        loop_var, seq_name, body = match.group(1), match.group(2), match.group(3)
        seq = ctx.get(seq_name) or ()
        parts: List[str] = []
        for item in seq:
            child_ctx = dict(ctx)
            child_ctx[loop_var] = item
            parts.append(render_mapping_value(body, child_ctx))
        return "".join(parts)

    def _expand_if(match: re.Match[str]) -> str:
        cond_name, truthy_body, falsy_body = match.group(1), match.group(2), match.group(3) or ""
        branch = truthy_body if bool(ctx.get(cond_name)) else falsy_body
        return render_mapping_value(branch, ctx)

    expanded = _FOR_BLOCK_RE.sub(_expand_for, template)
    expanded = _IF_BLOCK_RE.sub(_expand_if, expanded)
    return _render_vars(expanded, ctx)


# ── Reply traversal & field extraction ──────────────────────────────────────────────────────────────────────────────

def iter_reply_items(payload: Any, each_path: str) -> List[Tuple[Any, Optional[Any]]]:
    """Walks a dotted/array path such as `data.result[].values[]`, returning `(item, parent_dict)` pairs."""
    if not isinstance(payload, dict):
        raise LogReadError("source reply is not a JSON object")

    segments = [s for s in each_path.split(".") if s]
    nodes: List[Tuple[Any, Optional[Any]]] = [(payload, None)]

    for seg in segments:
        is_array = seg.endswith("[]")
        key = seg[:-2] if is_array else seg
        next_nodes: List[Tuple[Any, Optional[Any]]] = []

        for current, parent in nodes:
            if not isinstance(current, dict) or key not in current:
                raise LogReadError(f"source reply missing field '{key}' in '{each_path}'")
            target = current[key]
            if is_array:
                if target is None:
                    continue
                if not isinstance(target, list):
                    raise LogReadError(f"expected list at '{seg}' in '{each_path}', got {type(target).__name__}")
                elem_parent = current if isinstance(current, dict) else parent
                for elem in target:
                    next_nodes.append((elem, elem_parent))
            else:
                next_nodes.append((target, parent))
        nodes = next_nodes

    return nodes


def extract_reply_field(item: Any, parent: Optional[Any], expr: Optional[str], default: Any = "") -> Any:
    """Extracts `[0] | epoch_ns`, `[1]`, `^.stream.pod`, `value.[1] | int`, etc."""
    if not expr:
        return default
    parts = [p.strip() for p in expr.split("|")]
    path = parts[0]
    filt = parts[1] if len(parts) > 1 else None

    target: Any = item
    if path.startswith("^."):
        target = parent
        path = path[2:]

    for token in re.findall(r"\[\d+\]|[^.\[\]]+", path):
        if token.startswith("[") and token.endswith("]"):
            idx = int(token[1:-1])
            if not isinstance(target, (list, tuple)) or idx >= len(target):
                return default
            target = target[idx]
        else:
            if not isinstance(target, dict) or token not in target:
                return default
            target = target[token]

    if target is None:
        return default
    if filt == "epoch_ns":
        return int(target) / 1e9
    if filt == "float":
        return float(target)
    if filt == "int":
        return int(float(target))
    if filt == "snow_time":
        return dt.datetime.strptime(str(target), "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc).timestamp()
    if filt:
        raise ValueError(f"unsupported reply filter '{filt}'")
    return target


# ── Loki described purely as data (operations + capability mappings) ────────────────────────────────────────────────

LOKI_DATA_DEFINITION: Dict[str, Any] = {
    "name": "loki",
    "operations": [
        {
            "operation_id": "queryRange",
            "method": "GET",
            "path": "/loki/api/v1/query_range",
        },
        {
            "operation_id": "queryInstant",
            "method": "GET",
            "path": "/loki/api/v1/query",
        },
    ],
    "mappings": [
        {
            "capability": "logs.read",
            "operation": "queryRange",
            "request": {
                "query": (
                    "{{loki_selector}}"
                    "{% for t in contains %} |= {{t | quote}}{% endfor %}"
                    "{% for p in matching %} |~ {{p | quote}}{% endfor %}"
                    "{% for p in excluding %} !~ {{p | quote}}{% endfor %}"
                ),
                "start": "{{start | epoch_ns}}",
                "end": "{{end | epoch_ns}}",
                "limit": "{{limit}}",
                "direction": "{{direction}}",
            },
            "reply": {
                "each": "data.result[].values[]",
                "at": "[0] | epoch_ns",
                "text": "[1]",
                "instance": "^.stream.pod",
                "namespace": "^.stream.namespace",
            },
            "supports": ["contains", "matching", "excluding"],
        },
        {
            "capability": "logs.count",
            "operation": "queryInstant",
            "request": {
                "query": "sum(count_over_time({{loki_selector}}[{{window_s}}s]))",
                "time": "{{end | epoch_ns}}",
            },
            "reply": {
                "each": "data.result[]",
                "value": "value[1] | int",
            },
            "supports": [],
        },
    ],
}

LOKI_OPERATIONS: Dict[str, OperationSpec] = {
    op["operation_id"]: OperationSpec.from_dict(op) for op in LOKI_DATA_DEFINITION["operations"]
}
LOKI_MAPPINGS: Dict[str, CapabilityMapping] = {
    m["capability"]: CapabilityMapping.from_dict(m) for m in LOKI_DATA_DEFINITION["mappings"]
}


def build_auth_headers(credentials: Optional[Mapping[str, Any]]) -> Dict[str, str]:
    """Builds HTTP auth headers from a Vault credential map without ever logging or storing raw secrets on repr."""
    if not credentials:
        return {}
    token = credentials.get("bearer_token") or credentials.get("api_token") or credentials.get("token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    user = credentials.get("username") or credentials.get("user")
    password = credentials.get("password")
    if user and password is not None:
        encoded = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
        return {"Authorization": f"Basic {encoded}"}
    api_key = credentials.get("api_key")
    header_name = str(credentials.get("header_name") or "X-API-Key")
    if api_key:
        return {header_name: str(api_key)}
    return {}


# ── RegisteredLogReader ─────────────────────────────────────────────────────────────────────────────────────────────

class RegisteredLogReader(LogReader):
    """Generic LogReader driven purely by concrete tool operations + capability mappings."""
    source = "registered"

    def __init__(
        self,
        url: str,
        operations: Mapping[str, Union[OperationSpec, Mapping[str, Any]]] = LOKI_OPERATIONS,
        mappings: Mapping[str, Union[CapabilityMapping, Mapping[str, Any]]] = LOKI_MAPPINGS,
        *,
        headers: Optional[Mapping[str, str]] = None,
        credentials: Optional[Mapping[str, Any]] = None,
        timeout: float = 10.0,
        source_name: str = "registered",
        search_command_template: Optional[str] = None,
    ):
        super().__init__(timeout=timeout, url=url)
        if not url or not str(url).strip():
            raise ValueError("RegisteredLogReader requires a non-empty endpoint url")
        self.base_url = str(url).rstrip("/")
        self.operations: Dict[str, OperationSpec] = {
            k: (v if isinstance(v, OperationSpec) else OperationSpec.from_dict(v))
            for k, v in operations.items()
        }
        self.mappings: Dict[str, CapabilityMapping] = {
            k: (v if isinstance(v, CapabilityMapping) else CapabilityMapping.from_dict(v))
            for k, v in mappings.items()
        }
        self._headers: Dict[str, str] = {**build_auth_headers(credentials), **dict(headers or {})}
        self.source = source_name
        self._search_command_template = search_command_template
        self.last_truncated: bool = False

    def __repr__(self) -> str:
        return f"RegisteredLogReader(source={self.source!r}, base_url={self.base_url!r}, capabilities={sorted(self.mappings)!r})"

    @classmethod
    def from_tool_definition(
        cls,
        url: str,
        definition: Mapping[str, Any],
        *,
        credentials: Optional[Mapping[str, Any]] = None,
        headers: Optional[Mapping[str, str]] = None,
        timeout: float = 10.0,
    ) -> "RegisteredLogReader":
        ops = {op["operation_id"]: OperationSpec.from_dict(op) for op in definition.get("operations") or []}
        maps = {m["capability"]: CapabilityMapping.from_dict(m) for m in definition.get("mappings") or []}
        return cls(
            url=url,
            operations=ops,
            mappings=maps,
            credentials=credentials,
            headers=headers,
            timeout=timeout,
            source_name=str(definition.get("name") or "registered"),
        )

    def _resolve_operation(self, capability: str) -> Tuple[CapabilityMapping, OperationSpec]:
        if capability not in self.mappings:
            raise LogReadError(f"capability '{capability}' is not mapped on source '{self.source}'")
        mapping = self.mappings[capability]
        if mapping.operation not in self.operations:
            raise LogReadError(f"mapped operation '{mapping.operation}' is not defined on source '{self.source}'")
        op = self.operations[mapping.operation]
        if capability.startswith("logs.") and op.method != "GET":
            raise LogReadError(
                f"capability '{capability}' is read-only and refuses non-GET operation '{op.operation_id}' ({op.method})"
            )
        return mapping, op

    @staticmethod
    def _build_context(
        namespace: Union[str, Sequence[str]],
        workload: Optional[str],
        start: float,
        end: float,
        *,
        contains: Sequence[str] = (),
        matching: Sequence[str] = (),
        excluding: Sequence[str] = (),
        supports: Sequence[str] = (),
        limit: int = 100,
        newest_first: bool = True,
    ) -> Dict[str, Any]:
        names = [namespace] if isinstance(namespace, str) else list(namespace)
        exact = len(names) == 1 and "*" not in names[0]
        return {
            "namespace": names[0] if exact else "|".join(names),
            "namespaces": names,
            "namespace_exact": exact,
            "loki_selector": LokiReader._selector(namespace, workload),
            "workload": workload or "",
            "workload_prefix_regex": (re.escape(workload) + ".*") if workload else "",
            "start": start,
            "end": end,
            "window_s": max(1, int(end - start)),
            "limit": limit,
            "newest_first": newest_first,
            "direction": "BACKWARD" if newest_first else "FORWARD",
            "contains": list(contains) if "contains" in supports else [],
            "matching": list(matching) if "matching" in supports else [],
            "excluding": list(excluding) if "excluding" in supports else [],
        }

    async def _execute(self, op: OperationSpec, rendered_request: Mapping[str, Any]) -> Dict[str, Any]:
        path = op.path.lstrip("/")
        if isinstance(rendered_request.get("path"), Mapping):
            for k, v in rendered_request["path"].items():
                path = path.replace("{" + str(k) + "}", str(v))
            query_params = dict(rendered_request.get("query") or {})
        elif isinstance(rendered_request.get("query"), Mapping):
            query_params = dict(rendered_request["query"])
        else:
            query_params = {k: v for k, v in rendered_request.items() if v is not None and v != ""}

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.request(
                op.method,
                f"{self.base_url}/{path}",
                params=query_params,
                headers=self._headers or None,
            )
            resp.raise_for_status()
            ctype = (resp.headers.get("content-type") or "").lower()
            if "text/html" in ctype or "application/xhtml" in ctype:
                raise LogReadError(
                    f"source '{self.source}' returned HTML instead of JSON on '{op.operation_id}' (instance may be sleeping or misconfigured)"
                )
            try:
                payload = resp.json()
            except ValueError as exc:
                raise LogReadError(
                    f"source '{self.source}' returned non-JSON body on '{op.operation_id}': {exc}"
                ) from exc
            if not isinstance(payload, dict):
                raise LogReadError(
                    f"source '{self.source}' returned {type(payload).__name__}, expected JSON object"
                )
            return payload

    @staticmethod
    def _post_filter(
        lines: List[LogLine],
        contains: Sequence[str],
        matching: Sequence[str],
        excluding: Sequence[str],
        supports: Sequence[str],
    ) -> List[LogLine]:
        need_contains = () if "contains" in supports else tuple(contains)
        need_matching = () if "matching" in supports else tuple(re.compile(p) for p in matching)
        need_excluding = () if "excluding" in supports else tuple(re.compile(p) for p in excluding)
        if not (need_contains or need_matching or need_excluding):
            return lines

        out: List[LogLine] = []
        for line in lines:
            if any(t not in line.text for t in need_contains):
                continue
            if any(not rx.search(line.text) for rx in need_matching):
                continue
            if any(rx.search(line.text) for rx in need_excluding):
                continue
            out.append(line)
        return out

    async def lines(
        self,
        namespace: Union[str, Sequence[str]],
        workload: Optional[str],
        start: float,
        end: float,
        *,
        contains: Sequence[str] = (),
        matching: Sequence[str] = (),
        excluding: Sequence[str] = (),
        limit: int = 100,
        newest_first: bool = True,
    ) -> List[LogLine]:
        mapping, op = self._resolve_operation("logs.read")
        ctx = self._build_context(
            namespace,
            workload,
            start,
            end,
            contains=contains,
            matching=matching,
            excluding=excluding,
            supports=mapping.supports,
            limit=limit,
            newest_first=newest_first,
        )
        rendered_req = render_mapping_value(mapping.request, ctx)
        payload = await self._execute(op, rendered_req)
        pairs = iter_reply_items(payload, mapping.reply["each"])

        raw_lines: List[LogLine] = []
        for item, parent in pairs:
            if isinstance(item, (list, tuple)) and len(item) < 2:
                continue
            at = float(extract_reply_field(item, parent, mapping.reply.get("at"), 0.0))
            text = str(extract_reply_field(item, parent, mapping.reply.get("text"), ""))
            instance = str(extract_reply_field(item, parent, mapping.reply.get("instance"), ""))
            ns = str(extract_reply_field(item, parent, mapping.reply.get("namespace"), ""))
            raw_lines.append(LogLine(at, instance, text, ns))

        needs_post_filter = (
            (bool(contains) and "contains" not in mapping.supports)
            or (bool(matching) and "matching" not in mapping.supports)
            or (bool(excluding) and "excluding" not in mapping.supports)
        )
        self.last_truncated = bool(needs_post_filter and len(raw_lines) >= limit)

        filtered = self._post_filter(raw_lines, contains, matching, excluding, mapping.supports)
        return sorted(filtered, key=lambda l: l.at, reverse=newest_first)

    async def count(
        self,
        namespace: Union[str, Sequence[str]],
        workload: Optional[str],
        start: float,
        end: float,
    ) -> int:
        mapping, op = self._resolve_operation("logs.count")
        ctx = self._build_context(namespace, workload, start, end, supports=mapping.supports)
        rendered_req = render_mapping_value(mapping.request, ctx)
        payload = await self._execute(op, rendered_req)
        pairs = iter_reply_items(payload, mapping.reply["each"])
        val_expr = mapping.reply.get("value")
        return sum(int(extract_reply_field(item, parent, val_expr, 0)) for item, parent in pairs)

    def search_command(
        self,
        text: str,
        hours: int,
        namespace: Union[str, Sequence[str]] = "*",
        excluding: Sequence[str] = (),
    ) -> str:
        if self._search_command_template:
            return render_mapping_value(
                self._search_command_template,
                {"base_url": self.base_url, "text": text, "hours": hours, "namespace": namespace, "excluding": excluding},
            )
        return LokiReader(timeout=self.timeout, url=self.base_url).search_command(
            text, hours, namespace=namespace, excluding=excluding
        )


# ── Tenant connection resolution via tool-registry hand-out + Loki fallback ─────────────────────────────────────────

_DEFAULT_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "loki": LOKI_DATA_DEFINITION,
}

# (tenant_id, capability) -> (expires_monotonic, LogReader)
_READER_CACHE: Dict[Tuple[str, str], Tuple[float, LogReader]] = {}
DEFAULT_HANDOUT_TTL_S = 60.0
HANDOUT_TIMEOUT_S = 5.0


def clear_registered_reader_cache() -> None:
    _READER_CACHE.clear()


def _tool_registry_handout_url(capability: str, base_url: Optional[str] = None) -> str:
    raw = (
        base_url
        or os.getenv("GH_ENDPOINTS__TOOL_REGISTRY_URL")
        or os.getenv("TOOL_REGISTRY_URL")
        or settings.endpoints.get("TOOL_REGISTRY_URL")
        or "http://tool-registry-service.yantram-core.svc.cluster.local:4050"
    )
    # tool-registry serves this router under /tool_registry, not /api/v1; a configured address may end in either
    clean = str(raw).rstrip("/").removesuffix("/api/v1").removesuffix("/tool_registry")
    return f"{clean}/tool_registry/tools/assignments/handout/{capability}"


def _resolve_agent_headers() -> Dict[str, str]:
    try:
        from guardianhub.agents.auth import agent_auth_headers
        headers = dict(agent_auth_headers() or {})
        if headers:
            return headers
    except Exception:
        pass
    key = (os.getenv("GH_CREDENTIALS__AGENT_API_KEY") or os.getenv("AGENT_API_KEY") or "").strip()
    return {"X-Agent-Key": key} if key else {}


async def resolve_registered_log_reader(
    tenant_id: Optional[str] = None,
    *,
    capability: str = "logs.read",
    timeout: float = 10.0,
    registry_url: Optional[str] = None,
    http_get: Optional[Callable[..., Any]] = None,
    clock: Callable[[], float] = time.monotonic,
) -> LogReader:
    """
    Precedence (Step 3 design):
    1. Tenant's assigned connection for `capability` (`logs.read`) via tool-registry hand-out -> RegisteredLogReader
       - Explicit refusal (`granted=False`) raises AssignmentRefusedError.
       - If tool-registry is unreachable (network error / 5xx), falls back to built-in reader so AIOps can still read
         logs explaining why tool-registry is down.
    2. Without agent key / tenant context, falls back to `get_log_reader()` (`settings.logs.source`, default Loki).
    """
    from guardianhub.clients.log_reader import get_log_reader

    resolved_tenant = (tenant_id or "").strip()
    if not resolved_tenant:
        try:
            from guardianhub.tenancy import current_tenant
            resolved_tenant = str(current_tenant(None) or "").strip()
        except Exception:
            resolved_tenant = ""

    auth_headers = _resolve_agent_headers()
    if not resolved_tenant or not auth_headers:
        return get_log_reader(timeout=timeout)

    cache_key = (resolved_tenant, capability)
    now = clock()
    cached = _READER_CACHE.get(cache_key)
    if cached is not None and cached[0] > now:
        return cached[1]

    url = _tool_registry_handout_url(capability, base_url=registry_url)
    req_headers = {"X-Tenant-ID": resolved_tenant, **auth_headers}

    try:
        if http_get is not None:
            resp = await http_get(url, headers=req_headers)
        else:
            async with httpx.AsyncClient(timeout=HANDOUT_TIMEOUT_S) as client:
                resp = await client.get(url, headers=req_headers)
    except Exception:
        return get_log_reader(timeout=timeout)

    if resp.status_code >= 500:
        return get_log_reader(timeout=timeout)

    if resp.status_code in (401, 403):
        raise AssignmentRefusedError(
            tenant_id=resolved_tenant,
            capability=capability,
            reason="unauthorized_agent_key",
            message=f"tool-registry rejected X-Agent-Key (HTTP {resp.status_code})",
        )

    body = resp.json() if hasattr(resp, "json") else {}
    if not isinstance(body, dict):
        return get_log_reader(timeout=timeout)

    if not body.get("granted"):
        raise AssignmentRefusedError(
            tenant_id=resolved_tenant,
            capability=capability,
            reason=str(body.get("reason") or "not_assigned"),
            message=str(body.get("message") or f"No active '{capability}' assignment for tenant '{resolved_tenant}'."),
        )

    endpoint_url = str(body.get("endpoint_url") or "").strip() or (
        settings.endpoints.get("LOKI_URL") or "http://loki-service.yantram-obs.svc.cluster.local:3100"
    )
    tool_name = str(body.get("tool_name") or (body.get("settings") or {}).get("tool_name") or "loki").lower()
    definition = body.get("definition") or _DEFAULT_DEFINITIONS.get(tool_name, LOKI_DATA_DEFINITION)
    if "operations" in body and "mappings" in body:
        definition = {
            "name": tool_name,
            "operations": body["operations"],
            "mappings": body["mappings"],
        }

    reader = RegisteredLogReader.from_tool_definition(
        url=endpoint_url,
        definition=definition,
        credentials=body.get("credentials") if isinstance(body.get("credentials"), Mapping) else None,
        timeout=timeout,
    )

    try:
        ttl = float(body.get("cache_ttl_seconds") or DEFAULT_HANDOUT_TTL_S)
    except (TypeError, ValueError):
        ttl = DEFAULT_HANDOUT_TTL_S
    ttl = max(5.0, min(ttl, 600.0))
    _READER_CACHE[cache_key] = (now + ttl, reader)
    return reader
