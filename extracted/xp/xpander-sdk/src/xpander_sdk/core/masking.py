"""Data masking in the agent tool hook (RMP-256).

The platform compiles an org's plain-language masking rules into a deterministic spec once, at save time.
Here that spec is applied in code to every tool call: the arguments before they leave for the tool
(outbound) and the result before the model, the activity log, the offload file or a summary sees it
(inbound). No LLM runs per call.

- The effective spec comes from the controller (`GET /{org}/masking/effective`) per agent, task and tool,
  and is kept in-process for a short while; a spec already parsed for a revision is reused.
- `enabled: false` (masking off for the org: no `data_masking` flag, or no rule reaches it) makes every call a
  no-op after one cached check. An empty spec masks nothing and costs nothing per call.
- A spec that cannot be read (controller down, timeout, any error) is replaced by the key's last spec if it
  expired only minutes ago; otherwise it refuses the call only for an org this process has seen with a rule (an
  empty spec counts only with the controller's `has_rules: true`); any other org runs unmasked, so masking is never an outage dependency
  for orgs without rules. A failed read is not retried for FAILURE_RETRY_SECONDS; concurrent reads share one.
- A payload the engine cannot mask is withheld and the model reads a short error instead.
- Hits (rule, path, entity type, never a value) go to `POST /{org}/masking/hits`, off the call path.

The engine is a byte-for-byte copy of xpander_dev_utils.masking (`xpander_sdk/vendor/masking_engine`).
"""

import asyncio
import inspect
import json
from contextvars import ContextVar
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

import httpx
from loguru import logger
from pydantic_core import to_jsonable_python

from xpander_sdk.core.xpander_api_client import APIClient
from xpander_sdk.vendor.masking_engine.masking import (
    MaskingError,
    MaskingHit,
    MaskingSpec,
    apply,
    fail_closed_payload,
)

EFFECTIVE_PATH = "/masking/effective"
HITS_PATH = "/masking/hits"
# a policy change reaches a running agent within this long
SPEC_TTL_SECONDS = 30.0
FETCH_TIMEOUT_SECONDS = 1.5
# a key whose read failed is not read again for this long
FAILURE_RETRY_SECONDS = 30.0
# for an org known to mask (whose calls are refused meanwhile) a failed read is retried sooner
ENABLED_FAILURE_RETRY_SECONDS = 3.0
# while reads fail, a spec that expired less than this long ago is still applied instead of refusing the call
STALE_SPEC_SECONDS = 300.0
HITS_TIMEOUT_SECONDS = 10.0
# the controller accepts at most this many hits per report
MAX_REPORTED_HITS = 200
_MAX_CACHED_SPECS = 1024

REFUSED_CALL_MESSAGE = (
    "This call was not sent: the data masking policy could not be applied to it. "
    "Retry it in a moment, or, if the work is already done, give the final answer now."
)


# what a record of a call keeps of a value the masking rules could not be applied to
WITHHELD_VALUE = "[WITHHELD]"


class MaskingUnavailable(MaskingError):
    """The effective spec could not be read: the call is refused."""


class MaskedToolError(Exception):
    """A tool's error, raised again with its text masked."""


@dataclass
class _Cached:
    expires: float
    spec: Optional[MaskingSpec]
    revision: Optional[str]


# (org, agent, task, tool, mcp server) -> the last answer; spec None means nothing to mask
_specs: Dict[Tuple[Optional[str], ...], _Cached] = {}
# org -> when it was last answered with enabled: false
_disabled_orgs: Dict[str, float] = {}
# org -> when it was last answered with a rule; only these orgs fail closed when the spec cannot be read
_enabled_orgs: Dict[str, float] = {}
# key -> when its read last failed; not read again for a while
_failed: Dict[Tuple[Optional[str], ...], float] = {}
# key -> the read in flight, shared by every call that needs it
_inflight: Dict[Tuple[Optional[str], ...], "asyncio.Task[Any]"] = {}
_parsed: Dict[str, MaskingSpec] = {}
_background: Set["asyncio.Task[Any]"] = set()


def tool_payload(arguments: Any) -> Any:
    """The tool's own arguments, read the same on every path: a repository tool's `payload`, else the call's arguments."""
    if isinstance(arguments, dict) and isinstance(arguments.get("payload"), dict):
        return arguments["payload"]
    return arguments


def is_exempt(tool_name: str) -> bool:
    """The SDK's own tools (workspace, planning, finalize, the dynamic-tools meta tools) are not masked."""
    from xpander_sdk.modules.backend.utils.tool_call_events import (
        should_skip_tool_report,
    )

    return (
        not tool_name
        or tool_name.startswith("xp")
        or should_skip_tool_report(tool_name)
    )


def _parse(spec_json: Any, revision: Optional[str]) -> MaskingSpec:
    # the revision is a digest of the effective spec itself, so one revision is one spec whoever asked
    if revision and revision in _parsed:
        return _parsed[revision]
    spec = MaskingSpec.model_validate(spec_json or {})
    if revision:
        if len(_parsed) >= _MAX_CACHED_SPECS:
            _parsed.clear()
        _parsed[revision] = spec
    return spec


def _has_rules(spec_json: Any) -> bool:
    """Whether an answered spec holds anything to apply; one that is not a mapping is malformed and counts (fail closed)."""
    if not isinstance(spec_json, dict):
        return spec_json is not None
    return bool(spec_json.get("rules")) or spec_json.get("allow_fields") is not None


def _route_missing(exc: httpx.HTTPStatusError) -> bool:
    """A controller older than masking answers FastAPI's bare 404: no policy can exist there."""
    try:
        return exc.response.json().get("detail") == "Not Found"
    except Exception:
        return False


async def effective_spec(
    configuration: Any,
    agent_id: str,
    task_id: Optional[str],
    tool_id: Optional[str],
    mcp_server_id: Optional[str],
) -> Tuple[Optional[MaskingSpec], Optional[str]]:
    """(spec, revision) for this call, (None, None) when nothing is masked. Raises MaskingUnavailable.

    Fails open (no masking) when the spec cannot be read for an org this process never saw with masking on;
    fails closed only for an org it did. One read per key at a time; a failed read is not retried for a while.
    """
    org = getattr(configuration, "organization_id", None) or ""
    now = time.monotonic()
    disabled_at = _disabled_orgs.get(org)
    if disabled_at is not None and now - disabled_at < SPEC_TTL_SECONDS:
        return None, None
    key = (org, agent_id, task_id, tool_id, mcp_server_id)
    cached = _specs.get(key)
    if cached is not None and cached.expires > now:
        return cached.spec, cached.revision
    failed_at = _failed.get(key)
    retry_after = ENABLED_FAILURE_RETRY_SECONDS if org in _enabled_orgs else FAILURE_RETRY_SECONDS
    if failed_at is not None and now - failed_at < retry_after:
        return _unavailable(org, key, "recent failure", log=False)

    loop = asyncio.get_running_loop()
    inflight = _inflight.get(key)
    if inflight is None or inflight.done() or inflight.get_loop() is not loop:
        inflight = loop.create_task(
            _read_spec(configuration, org, key, agent_id, task_id, tool_id, mcp_server_id)
        )
        _inflight[key] = inflight
        inflight.add_done_callback(lambda done, key=key: _read_done(key, done))
    # shielded: a caller that is cancelled does not cancel the read the others wait on
    return await asyncio.shield(inflight)


def _read_done(key: Tuple[Optional[str], ...], done: "asyncio.Task[Any]") -> None:
    if _inflight.get(key) is done:
        _inflight.pop(key, None)
    if not done.cancelled():
        # retrieved here too, so a read whose waiters were all cancelled logs no "never retrieved" error
        done.exception()


async def _read_spec(
    configuration: Any,
    org: str,
    key: Tuple[Optional[str], ...],
    agent_id: str,
    task_id: Optional[str],
    tool_id: Optional[str],
    mcp_server_id: Optional[str],
) -> Tuple[Optional[MaskingSpec], Optional[str]]:
    query = {
        name: value
        for name, value in (
            ("agent_id", agent_id),
            ("task_id", task_id),
            ("tool_id", tool_id),
            ("mcp_server_id", mcp_server_id),
        )
        if value
    }
    try:
        body = await asyncio.wait_for(
            APIClient(configuration=configuration).make_request(
                path=EFFECTIVE_PATH, method="GET", query=query
            ),
            timeout=FETCH_TIMEOUT_SECONDS,
        )
        if not isinstance(body, dict):
            raise MaskingUnavailable("unexpected answer")
        enabled = bool(body.get("enabled"))
        rules = enabled and _has_rules(body.get("spec"))
        if enabled and (rules or body.get("has_rules") is True):
            # the org has a rule (here, or elsewhere per the controller): from here it fails closed, even if the spec will not parse
            _enabled_orgs[org] = time.monotonic()
        # an empty spec masks nothing: the call runs as without masking, at no per-call cost
        spec = _parse(body.get("spec"), body.get("revision")) if rules else None
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 404 and _route_missing(exc):
            enabled, spec, body = False, None, {}
        else:
            return _failed_read(org, key, f"HTTP {exc.response.status_code}")
    except Exception as exc:
        return _failed_read(org, key, type(exc).__name__)

    now = time.monotonic()
    _failed.pop(key, None)
    if not enabled:
        _disabled_orgs[org] = now
        _enabled_orgs.pop(org, None)
        return None, None
    _disabled_orgs.pop(org, None)
    if spec is not None or body.get("has_rules") is True:
        _enabled_orgs[org] = now
    if len(_specs) >= _MAX_CACHED_SPECS:
        _specs.clear()
    revision = body.get("revision") if spec is not None else None
    _specs[key] = _Cached(expires=now + SPEC_TTL_SECONDS, spec=spec, revision=revision)
    return spec, revision


def _failed_read(
    org: str, key: Tuple[Optional[str], ...], reason: str
) -> Tuple[None, None]:
    if len(_failed) >= _MAX_CACHED_SPECS:
        _failed.clear()
    # a controller outage costs one timed-out read per key per window, not one per call
    _failed[key] = time.monotonic()
    return _unavailable(org, key, reason)


def _unavailable(
    org: str, key: Tuple[Optional[str], ...], reason: str, log: bool = True
) -> Tuple[Optional[MaskingSpec], Optional[str]]:
    stale = _specs.get(key)
    if stale is not None and stale.expires + STALE_SPEC_SECONDS > time.monotonic():
        # the last spec this key was answered with still masks the call while the controller is unreachable
        if log:
            logger.warning(
                f"[masking] effective spec unavailable ({reason}); applying the last known spec"
            )
        return stale.spec, stale.revision
    if org not in _enabled_orgs:
        # never seen with masking on here: a controller outage must not stop the org's tool calls
        if log:
            logger.warning(
                f"[masking] effective spec unavailable ({reason}); org not known to mask, running unmasked"
            )
        return None, None
    if log:
        logger.warning(
            f"[masking] effective spec unavailable ({reason}); refusing the call"
        )
    raise MaskingUnavailable(reason)


def _jsonable(value: Any) -> Any:
    """Dates, ids, decimals and models as the model will read them; the engine refuses what it cannot see into."""
    return to_jsonable_python(value, fallback=str)


def _mask_value(
    spec: MaskingSpec, value: Any, direction: str = "inbound"
) -> Tuple[Any, List[MaskingHit]]:
    """`value` masked; a value with nothing to mask comes back as it was, never converted."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return apply(spec, value, direction) if isinstance(value, str) else (value, [])
    masked, hits = apply(spec, _jsonable(value), direction)
    return (masked if hits else value), hits


def mask_result(spec: MaskingSpec, result: Any) -> Tuple[Any, List[MaskingHit]]:
    """The tool result masked in whichever shape it arrived. Raises MaskingError."""
    from xpander_sdk.modules.tools_repository.models.tool_invocation_result import (
        ToolInvocationResult,
    )

    if isinstance(result, ToolInvocationResult):
        masked, hits = _mask_value(spec, result.result)
        if hits:
            result.result = masked
        return result, hits
    content = getattr(result, "content", None)
    if not isinstance(result, (dict, list, str)) and isinstance(
        content, (dict, list, str)
    ):
        masked, hits = apply(spec, content, "inbound")
        if hits:
            result.content = masked
        return result, hits
    return _mask_value(spec, result)


def withheld_result(error: BaseException) -> str:
    """What the model reads instead of a result that could not be masked."""
    return json.dumps(fail_closed_payload(error))


@dataclass
class ToolCallMasking:
    """Masking for one tool call: arguments before dispatch, the result after it."""

    configuration: Any
    agent_id: str
    task_id: Optional[str]
    tool_name: str
    tool_id: Optional[str]
    mcp_server_id: Optional[str]
    spec: MaskingSpec
    revision: Optional[str]
    hits: List[MaskingHit] = field(default_factory=list)

    @classmethod
    async def before_dispatch(
        cls,
        configuration: Any,
        agent_id: str,
        task_id: Optional[str],
        tool_name: str,
        tool_id: Optional[str],
        mcp_server_id: Optional[str],
        arguments: Any,
    ) -> Tuple[Optional["ToolCallMasking"], Optional[str]]:
        """(masking, refusal): masks `arguments` in place; a refusal means the call must not be sent."""
        try:
            spec, revision = await effective_spec(
                configuration, agent_id, task_id, tool_id, mcp_server_id
            )
        except MaskingError:
            return None, REFUSED_CALL_MESSAGE
        if spec is None:
            return None, None
        masking = cls(
            configuration=configuration,
            agent_id=agent_id,
            task_id=task_id,
            tool_name=tool_name,
            tool_id=tool_id,
            mcp_server_id=mcp_server_id,
            spec=spec,
            revision=revision,
        )
        if isinstance(arguments, dict) and arguments:
            masked, refusal = masking.mask_arguments(arguments)
            if refusal is not None:
                return None, refusal
            if masked is not arguments:
                # agno reads its own arguments dict, so the masked values go into it in place
                arguments.clear()
                arguments.update(masked)
        return masking, None

    def mask_arguments(self, arguments: Any) -> Tuple[Any, Optional[str]]:
        """(arguments, refusal): the arguments masked (the same object when nothing matched), or why the call is refused."""
        if not arguments:
            return arguments, None
        try:
            masked, hits = _mask_value(self.spec, arguments, "outbound")
        except MaskingError as exc:
            logger.warning(
                f"[masking] arguments of '{self.tool_name}' could not be masked: {type(exc).__name__}"
            )
            self._report("outbound", [], failed_closed=True)
            return arguments, REFUSED_CALL_MESSAGE
        if not hits:
            return arguments, None
        self.hits.extend(hits)
        self._report("outbound", hits)
        return masked, None

    def masked_view(self, value: Any) -> Any:
        """A copy of call arguments masked for a record of the call (activity row, ledger, run history), in the shape
        they came in; hits are not reported again. Values the rules cannot be applied to are withheld."""
        if not value:
            return value
        try:
            masked, _ = _mask_value(self.spec, value, "outbound")
        except Exception as exc:
            logger.warning(
                f"[masking] recorded arguments of '{self.tool_name}' withheld: {type(exc).__name__}"
            )
            if isinstance(value, dict):
                return {key: WITHHELD_VALUE for key in value}
            return WITHHELD_VALUE
        if isinstance(value, dict) and not isinstance(masked, dict):
            return {key: WITHHELD_VALUE for key in value}
        return masked

    def after_dispatch(self, result: Any) -> Any:
        """The result masked, or the fail-closed error when it cannot be; never raises."""
        if inspect.isasyncgen(result):
            return self._mask_async_stream(result)
        if inspect.isgenerator(result):
            return (self.after_dispatch(chunk) for chunk in result)
        try:
            masked, hits = mask_result(self.spec, result)
        except MaskingError as exc:
            logger.warning(
                f"[masking] result of '{self.tool_name}' withheld: {type(exc).__name__}"
            )
            self._report("inbound", [], failed_closed=True)
            return withheld_result(exc)
        except Exception as exc:
            logger.warning(
                f"[masking] result of '{self.tool_name}' withheld: {type(exc).__name__}"
            )
            self._report("inbound", [], failed_closed=True)
            return withheld_result(MaskingError(type(exc).__name__))
        if hits:
            self.hits.extend(hits)
            self._report("inbound", hits)
        return masked

    async def _mask_async_stream(self, stream: Any) -> Any:
        async for chunk in stream:
            yield self.after_dispatch(chunk)

    def mask_invocation(self, invocation: Any) -> Any:
        """A ToolInvocationResult masked in place; one that cannot be is turned into the fail-closed error."""
        try:
            _, hits = mask_result(self.spec, invocation)
        except Exception as exc:
            logger.warning(
                f"[masking] result of '{self.tool_name}' withheld: {type(exc).__name__}"
            )
            self._report("inbound", [], failed_closed=True)
            invocation.result = fail_closed_payload(exc)
            invocation.is_error = True
            return invocation
        if hits:
            self.hits.extend(hits)
            self._report("inbound", hits)
        return invocation

    def mask_exception(self, error: BaseException, masked_text: str) -> None:
        """An exception the framework acts on keeps its class; its words are replaced by the masked ones."""
        error.args = (masked_text,)
        for attribute in ("user_message", "agent_message"):
            value = getattr(error, attribute, None)
            if isinstance(value, str):
                try:
                    setattr(error, attribute, apply(self.spec, value, "inbound")[0])
                except MaskingError as exc:
                    setattr(error, attribute, withheld_result(exc))

    def mask_error(self, text: str) -> Tuple[str, bool]:
        """(text, changed): a failed call's error text masked, or the fail-closed error when it cannot be."""
        try:
            masked, hits = apply(self.spec, text, "inbound")
        except MaskingError as exc:
            self._report("inbound", [], failed_closed=True)
            return withheld_result(exc), True
        if hits:
            self.hits.extend(hits)
            self._report("inbound", hits)
        return masked, bool(hits)

    def _report(
        self, direction: str, hits: List[MaskingHit], failed_closed: bool = False
    ) -> None:
        if not hits and not failed_closed:
            return
        logger.info(
            f"[masking] {direction} '{self.tool_name}': {len(hits)} hit(s)"
            + (" (withheld)" if failed_closed else "")
        )
        body = {
            "agent_id": self.agent_id,
            "via": "sdk",
            "task_id": self.task_id,
            "tool_id": self.tool_id,
            "mcp_server_id": self.mcp_server_id,
            "tool_name": self.tool_name,
            "direction": direction,
            "revision": self.revision,
            "failed_closed": failed_closed,
            "hits": [hit.model_dump(mode="json") for hit in hits[:MAX_REPORTED_HITS]],
        }
        try:
            task = asyncio.get_running_loop().create_task(
                _send_hits(self.configuration, body)
            )
        except RuntimeError:
            return
        _background.add(task)
        task.add_done_callback(_background.discard)


# the masking of the xp_execute_tool call in flight; the dispatcher masks the inner tool with it
dispatch_masking: ContextVar[Optional[ToolCallMasking]] = ContextVar(
    "xpander_dispatch_masking", default=None
)


async def _send_hits(configuration: Any, body: Dict[str, Any]) -> None:
    """Best effort: an audit report never blocks or fails the tool call."""
    try:
        await asyncio.wait_for(
            APIClient(configuration=configuration).make_request(
                path=HITS_PATH, method="POST", payload=body
            ),
            timeout=HITS_TIMEOUT_SECONDS,
        )
    except Exception as exc:
        logger.warning(f"[masking] hits report failed: {type(exc).__name__}")
