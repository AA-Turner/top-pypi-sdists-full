"""Keep an agent's tool calls from changing data while it is evaluated, or tell when they may have.

``evaluation.optimize()`` runs the agent once per candidate and record, a few hundred times: a tool that
refunds, sends an email or creates a ticket does it for real each time. A tool may change data unless it
declares ``read_only_hint=True`` (MCP's rule: a tool that declares nothing may write), is a built-in tool
of the agent's sandbox, is named in ``read_only_tools``, or is mocked. Its calls are either:

- blocked (``AgentSystem(allow_side_effects=False)``): the call does not run, the model reads why, and the
  run counts it in the generation's metadata (``blocked_tool_calls``);
- watched (the default in ``optimize()``): the call runs, the run counts it (``may_write_tool_calls``),
  and ``optimize()`` lists those tools in a warning at the end.

A Python tool of the agent (or of one of its subagents) is replaced in a copy of the agent: by its mock
when ``mocked_tools`` has one, by a stub that tells the model it did not run when blocked. A mocked tool of
an MCP server or a connector is answered by its mock through the Agents SDK's
``experimental.with_mocked_tools``: the model still gets the server's tool list. Every other call (a watched
Python tool's, an MCP server's, a connector's) goes through the Agents SDK's approvals: the copy asks for an
approval on each call, and this module answers it.

A mocked tool never runs its real code, whatever ``allow_side_effects`` says.

The Agents SDK is not imported here: the agent is from code, so its SDK is already loaded and reached
through the agent's own objects, or imported when a call needs one of its answers. A copy of an agent with
other tools has no public API in the Agents SDK yet, so the copy writes its tool list (``_mocked_copy``).
"""

from __future__ import annotations

import collections
import contextlib
import contextvars
import copy
import dataclasses
import fnmatch
import importlib
import inspect
import json
import re
from collections.abc import Callable, Iterator, Mapping, Sequence
from typing import Any

import structlog
from pydantic import BaseModel

logger = structlog.get_logger(__name__)

# The generation metadata keys that count, per tool, the calls the run did not let through, and the calls
# of tools that may change data the run let through while watching them.
BLOCKED_TOOL_CALLS = "blocked_tool_calls"
MAY_WRITE_TOOL_CALLS = "may_write_tool_calls"

_BLOCKED_MESSAGE = "Not run during this {activity}: this tool may change data"


@dataclasses.dataclass(frozen=True)
class FromRecord:
    """A mocked tool that answers with a value of the record the task runs: see :func:`from_record`."""

    path: str

    def read(self, record: Mapping[str, Any]) -> tuple[bool, Any]:
        """Whether the record has a value at ``path``, and that value."""
        value: Any = record
        for key in self.path.split("."):
            if not isinstance(value, Mapping) or key not in value:
                return False, None
            value = value[key]
        return True, value


def from_record(path: str) -> FromRecord:
    """Mock a tool with a value of the record the task runs, found at ``path`` (keys joined by dots).

    Each call of the tool answers with that value, whatever its arguments::

        records = [{"message": "Refund order 112-4839201", "fixtures": {"refund": {"status": "pending"}}}]
        AgentSystem(agent=build_agent, mocked_tools={"refund_order": from_record("fixtures.refund")})

    A record without a value there does not run the tool: the call is blocked, as a tool that may change
    data is during ``optimize()``.
    """
    if not isinstance(path, str) or not path or any(not key for key in path.split(".")):
        msg = f"from_record() takes the path of a value in the record, keys joined by dots, got {path!r}"
        raise ValueError(msg)
    return FromRecord(path)


type MockedTool = Callable[..., Any] | FromRecord


def check_mocked_tools(mocked_tools: Mapping[str, Any]) -> None:
    """Refuse, when the system is declared, a mock that is neither a function nor ``from_record(...)``."""
    for name, mock in mocked_tools.items():
        if not name:
            msg = "mocked_tools: a tool name can't be empty"
            raise ValueError(msg)
        if isinstance(mock, FromRecord) or (callable(mock) and not isinstance(mock, type)):
            continue
        msg = (
            f"mocked_tools[{name!r}] must be a function called in place of the tool, or "
            f"from_record('<path>'), got {type(mock).__name__}"
        )
        raise TypeError(msg)


@dataclasses.dataclass
class TaskCall:
    """One call of the task: the record ``from_record`` reads, and the tool calls the guard counted."""

    input_record: Mapping[str, Any]
    blocked: collections.Counter[str] = dataclasses.field(default_factory=collections.Counter)
    may_write: collections.Counter[str] = dataclasses.field(default_factory=collections.Counter)

    def metadata(self) -> dict[str, Any]:
        """The generation metadata of the counted calls; empty when there were none."""
        counts = {BLOCKED_TOOL_CALLS: self.blocked, MAY_WRITE_TOOL_CALLS: self.may_write}
        return {key: dict(counter) for key, counter in counts.items() if counter}


_TASK_CALL: contextvars.ContextVar[TaskCall | None] = contextvars.ContextVar("evaluation_task_call", default=None)


@contextlib.contextmanager
def task_call(input_record: Mapping[str, Any]) -> Iterator[TaskCall]:
    """One call of the task on ``input_record``: what ``from_record`` reads, and the tool calls it counts.

    The agent runs its tools in this process, in tasks started from the task's own: they see this call.
    """
    call = TaskCall(input_record=input_record)
    token = _TASK_CALL.set(call)
    try:
        yield call
    finally:
        _TASK_CALL.reset(token)


def _note_blocked(tool: str) -> None:
    call = _TASK_CALL.get()
    if call is not None:
        call.blocked[tool] += 1


def _note_may_write(tool: str) -> None:
    call = _TASK_CALL.get()
    if call is not None:
        call.may_write[tool] += 1


@dataclasses.dataclass(frozen=True)
class ToolGuard:
    """Answers the approvals of a guarded agent's calls: lets through what can't change data, refuses the
    rest, or counts it and lets it through when ``watch``. ``asks``: the agent asks for approvals itself
    (``permission_mode="ask"``), so a call the guard lets through is still the task's ``on_approval`` to
    answer."""

    python_tools: frozenset[str]  # the IDs of the Python tools, all mocked, stubbed or read-only in the copy
    stubbed: frozenset[str]  # the IDs of the Python tools replaced by a stub: their call only reads why
    asks: bool
    policy: Any = None  # the author's permission policy, rewritten in the copy: what it asks still asks
    read_only: tuple[str, ...] = ()  # AgentSystem.read_only_tools: tools the user says only read
    denies: bool = False  # the agent refuses every call (``permission_mode="deny"``): so does the guard
    watch: bool = False  # count the calls that may change data instead of refusing them
    server_mocks: frozenset[str] = frozenset()  # the IDs of the MCP and connector tools answered by a mock

    def on_approval(self, user_handler: Callable[..., Any] | None) -> Callable[..., Any]:
        """The approval handler of a turn: this guard, then the task's own ``on_approval`` when it has one."""

        async def answer(ctx: Any, request: Any, /) -> Any:
            agents = _agents_sdk()
            tool = request.tool
            if self.denies:
                return agents.DenyApproval()
            if tool.id in self.stubbed:
                # The stub runs, not the tool: it tells the model why, and counts the call.
                return agents.AllowApproval()
            may_run = self._may_run(tool)
            # Counted by ID: the name changes with how the model called the tool.
            if not may_run and not self.watch:
                _note_blocked(str(tool.id))
                return agents.DenyApproval()
            decision = await self._decide(agents, ctx, request, user_handler)
            if not may_run and isinstance(decision, agents.AllowApproval):
                # Watched: counted only once allowed. A call the task refuses, or leaves to a person, is not.
                _note_may_write(str(tool.id))
            return decision

        return answer

    async def _decide(self, agents: Any, ctx: Any, request: Any, user_handler: Callable[..., Any] | None) -> Any:
        """The answer without the guard: the task's own ``on_approval``, else the agent's author."""
        if user_handler is not None:
            decision = user_handler(ctx, request)
            return await decision if inspect.isawaitable(decision) else decision
        if self._author_asks(request):
            # Asked by the agent's author or one of its hooks, as without the guard: nobody answers it.
            return agents.KeepCallbackOpen()
        return agents.AllowApproval()

    def _author_asks(self, request: Any) -> bool:
        """Whether the call asks for an approval without the guard: the agent asks for every call, one of its
        hooks asked, or its permission policy asks for this one."""
        if self.asks or request.hook is not None:
            return True
        return self.policy is not None and policy_decision(self.policy, request.tool.id, request.input) == "ask"

    def _may_run(self, tool: Any) -> bool:
        if tool.kind == "builtin" or tool.id in self.python_tools or tool.id in self.server_mocks:
            return True
        if getattr(tool.annotations, "read_only_hint", None) is True:
            return True
        return declared_read_only(self.read_only, str(tool.id), str(tool.name or ""))


def declared_read_only(patterns: Sequence[str], tool_id: str, name: str) -> bool:
    """Whether ``AgentSystem.read_only_tools`` names the tool: by its name or its ID, ``*`` matching any
    characters (``"search_issues"``, ``"linear.search_*"``)."""
    return any(_matches_star(tool_id, p) or _matches_star(name, p) for p in patterns)


def _matches_star(text: str, pattern: str) -> bool:
    """``pattern`` matches ``text`` with ``*`` as the only wildcard: ``?`` or ``[`` match themselves."""
    regex = ".*".join(re.escape(part) for part in pattern.split("*"))
    return re.fullmatch(regex, text) is not None


def policy_decision(policy: Any, tool_id: str, arguments: Any) -> str:
    """What the author's ``policy`` decides for a call, as the Agents SDK documents ``PermissionRule``: the
    first rule whose ``tools`` match the tool ID applies, else the policy's ``default``. In that rule, a
    ``denylist`` match denies, a ``sensitive`` match asks, a non-empty ``allowlist`` allows a match and asks
    otherwise, and the rule's ``decision`` applies to the rest. Arguments match as JSON with sorted keys,
    with or without a space after ``:`` and ``,``."""
    texts = [
        json.dumps(arguments, sort_keys=True, default=str),
        json.dumps(arguments, sort_keys=True, default=str, separators=(",", ":")),
    ]

    def matches(patterns: Any) -> bool:
        return any(fnmatch.fnmatchcase(text, pattern) for pattern in patterns for text in texts)

    for rule in policy.rules:
        if not any(fnmatch.fnmatchcase(tool_id, pattern) for pattern in rule.tools):
            continue
        if matches(rule.denylist):
            return "deny"
        if matches(rule.sensitive):
            return "ask"
        if rule.allowlist:
            return "allow" if matches(rule.allowlist) else "ask"
        return str(rule.decision)
    return str(policy.default)


def guarded(
    agent: Any,
    mocked_tools: Mapping[str, MockedTool],
    *,
    block: bool,
    activity: str,
    read_only_tools: Sequence[str] = (),
    watch: bool = False,
) -> tuple[Any, ToolGuard | None]:
    """A copy of ``agent`` whose tools are mocked and, when ``block``, can't change data; the guard that
    answers its approvals (None when it needs none). ``agent`` is returned as is with nothing to do.

    ``watch`` (without ``block``) lets the calls that may change data run, and counts them.
    ``activity`` names the run in what the model reads of a blocked call (``"optimization"``).
    ``read_only_tools`` names tools that only read without declaring it: they run.
    """
    watch = watch and not block
    if not mocked_tools and not block and not watch:
        return agent, None
    bundle = getattr(agent, "_bundle", None)
    # An Agent built without tools of its own has no harness; its subagents may still have some.
    harness = getattr(bundle, "harness", None)
    if bundle is None or (harness is not None and not hasattr(harness, "_tools")):
        if not mocked_tools and not block:
            # Only watched: the tools run as without the guard, there is just nothing to count.
            logger.debug("The agent's tool calls can't be counted with this Agents SDK version", agent=agent.name)
            return agent, None
        # Fails closed: an agent whose tools can't be reached would run them for real.
        msg = (
            f"Agent {agent.name!r}: this Agents SDK version doesn't expose the agent's tools, so they can't be "
            "mocked nor kept from changing data: upgrade it (`pip install -U mistralai-agents`), or set "
            "AgentSystem(allow_side_effects=True) without mocked_tools to run them for real"
        )
        raise ImportError(msg)
    replacer = _ToolReplacer(mocked_tools, block=block, activity=activity, read_only_tools=read_only_tools)
    evaluated = agent.model_copy(update={"subagents": [replacer.subagent(s) for s in agent.subagents]})
    if harness is not None:
        tools = copy.copy(harness)
        tools._tools = tuple(replacer.tool(tool) for tool in harness.tools)
        evaluated._bundle = evaluated._bundle.model_copy(update={"harness": tools})
    server_mocks = {
        tool_id: mock for tool_id, mock in mocked_tools.items() if tool_id not in replacer.python_tool_names
    }
    unknown = sorted(tool_id for tool_id in server_mocks if "." not in tool_id)
    if unknown:
        msg = (
            f"mocked_tools: {', '.join(unknown)} is not a Python tool of agent {agent.name!r} "
            f"({', '.join(sorted(replacer.python_tool_names)) or 'it has none'}). Name a tool of an MCP server "
            "or a connector by its ID, <namespace>.<name>, such as 'connector_linear.create_issue'"
        )
        raise ValueError(msg)
    if server_mocks:
        evaluated = _with_server_mocks(evaluated, server_mocks, activity)
    if not block and not watch:
        return evaluated, None
    asks = evaluated.permission_mode == "ask" and evaluated.permission_policy is None
    denies = evaluated.permission_mode == "deny" and evaluated.permission_policy is None
    guard = ToolGuard(
        python_tools=frozenset(replacer.python_tool_ids),
        server_mocks=frozenset(server_mocks),
        stubbed=frozenset(replacer.stubbed_tool_ids),
        asks=asks,
        policy=evaluated.permission_policy,
        read_only=tuple(read_only_tools),
        denies=denies,
        watch=watch,
    )
    return _asking_for_approvals(evaluated), guard


def _with_server_mocks(agent: Any, mocks: Mapping[str, MockedTool], activity: str) -> Any:
    """A copy of ``agent`` whose MCP and connector tools in ``mocks`` (by tool ID) are answered by their mock."""
    try:
        experimental = importlib.import_module("mistralai.agents.experimental")
    except ImportError:
        experimental = None
    with_mocked_tools = getattr(experimental, "with_mocked_tools", None)
    if with_mocked_tools is None:
        msg = (
            f"mocked_tools: {', '.join(sorted(mocks))} needs an Agents SDK that can mock MCP and connector tools: "
            "upgrade it (`pip install -U mistralai-agents`)"
        )
        raise ImportError(msg)
    answers = {tool_id: _server_mock_handler(tool_id, mock, activity) for tool_id, mock in mocks.items()}
    try:
        return with_mocked_tools(agent, answers)
    except _agents_sdk().SdkError as error:
        # A tool ID of no MCP server or connector of the agent: the real tool would run.
        msg = f"mocked_tools: {error}"
        raise ValueError(msg) from error


def _server_mock_handler(tool_id: str, mock: MockedTool, activity: str) -> Callable[..., Any]:
    """The function the Agents SDK calls with an MCP or connector call's arguments: ``mock`` called like a
    Python tool's mock, by the arguments' names or with all of them, and its result as a tool result."""
    if isinstance(mock, FromRecord):

        async def from_record_value(arguments: dict[str, Any]) -> Any:
            call = _TASK_CALL.get()
            found, value = mock.read(call.input_record) if call is not None else (False, None)
            if not found:
                raise _blocked(tool_id, activity)
            return _server_result(value)

        return from_record_value

    async def mocked(arguments: dict[str, Any]) -> Any:
        result = _call_server_mock(mock, arguments)
        return _server_result(await result if inspect.isawaitable(result) else result)

    return mocked


def _call_server_mock(mock: Callable[..., Any], arguments: dict[str, Any]) -> Any:
    """``mock`` called with an MCP or connector call's ``arguments``: all of them as one dict when it takes a
    single parameter that names none of them (``mock_issue(arguments)``), else by name, without those it does
    not take. The model often leaves out optional arguments or sends extra ones: a mock gives the first a
    default, and ignores the second unless it takes ``**kwargs``."""
    try:
        parameters = list(inspect.signature(mock).parameters.values())
    except (TypeError, ValueError):
        return mock(**arguments)
    if any(parameter.kind is inspect.Parameter.VAR_KEYWORD for parameter in parameters):
        return mock(**arguments)
    by_name = {
        parameter.name
        for parameter in parameters
        if parameter.kind in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)
    }
    takes_the_dict = len(parameters) == 1 and parameters[0].kind is not inspect.Parameter.KEYWORD_ONLY
    if takes_the_dict and parameters[0].name not in arguments:
        return mock(arguments)
    return mock(**{name: value for name, value in arguments.items() if name in by_name})


def _server_result(value: Any) -> Any:
    """``value`` as the Agents SDK takes a mock's result: a ``str``, a ``dict`` (structured content) or an
    ``agents.ToolResult``. A pydantic model is dumped; any other value becomes its JSON text."""
    if isinstance(value, str | dict | _agents_sdk().ToolResult):
        return value
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    return json.dumps(value, default=str)


def _asking_for_approvals(agent: Any) -> Any:
    """``agent`` asking for an approval on every call its author lets run, so the guard sees each one.

    An agent with a permission policy can't take ``permission_mode="ask"``: its policy is rewritten so that
    what it allows asks. What it denies stays denied, what it asks still asks (``ToolGuard.policy`` tells them
    apart).
    """
    policy = agent.permission_policy
    if policy is None:
        # An agent that refuses every call keeps refusing them: the guard has nothing to let through.
        if agent.permission_mode == "deny":
            return agent
        return agent.model_copy(update={"permission_mode": "ask"})
    rules = tuple(
        rule.model_copy(
            update={"decision": "ask" if rule.decision == "allow" or rule.allowlist else rule.decision, "allowlist": ()}
        )
        for rule in policy.rules
    )
    default = "ask" if policy.default == "allow" else policy.default
    return agent.model_copy(
        update={"permission_policy": policy.model_copy(update={"default": default, "rules": rules})}
    )


class _ToolReplacer:
    """Replaces the Python tools of an agent tree: by their mock, or by a stub when they may change data."""

    def __init__(
        self,
        mocked_tools: Mapping[str, MockedTool],
        *,
        block: bool,
        activity: str,
        read_only_tools: Sequence[str] = (),
    ) -> None:
        self._mocked_tools = mocked_tools
        self._read_only_tools = read_only_tools
        self._block = block
        self._activity = activity
        self.python_tool_names: set[str] = set()
        self.python_tool_ids: set[str] = set()
        self.stubbed_tool_ids: set[str] = set()

    def subagent(self, subagent: Any) -> Any:
        """A copy of ``subagent`` with its own tools replaced. A subagent that leaves ``tools`` or ``subagents``
        unset keeps them unset: it gets its parent's, already replaced."""
        copied = copy.copy(subagent)
        if subagent.tools is not None:
            copied._tools = tuple(self.tool(tool) for tool in subagent.tools)
        if getattr(subagent, "subagents", None) is not None:
            copied._subagents = tuple(self.subagent(child) for child in subagent.subagents)
        return copied

    def tool(self, tool: Any) -> Any:
        tool = _authored(tool)
        if not _is_python_tool(tool):
            # A client tool: its calls ask for an approval first, which ToolGuard answers before the task's
            # on_client_tool ever sees them.
            return tool
        self.python_tool_names.add(tool.name)
        tool_id = f"{tool.namespace}.{tool.name}"
        self.python_tool_ids.add(tool_id)
        mock = self._mocked_tools.get(tool.name)
        if mock is not None:
            return _with_handler(tool, _mock_handler(tool, tool_id, mock, self._activity))
        if self._block and not self._reads_only(tool, tool_id):
            self.stubbed_tool_ids.add(tool_id)
            return _with_handler(tool, _blocked_handler(tool_id, self._activity))
        if not self._block and not self._reads_only(tool, tool_id):
            # Watched: the tool runs, and its call asks for an approval the guard counts.
            self.python_tool_ids.discard(tool_id)
        return tool

    def _reads_only(self, tool: Any, tool_id: str) -> bool:
        if getattr(tool.annotations, "read_only_hint", None) is True:
            return True
        return declared_read_only(self._read_only_tools, tool_id, tool.name)


def _is_python_tool(tool: Any) -> bool:
    return all(hasattr(tool, attr) for attr in ("handler", "input_model", "tool_definition", "namespace"))


def _authored(tool: Any) -> Any:
    """``tool`` as the agent runs it: a plain function of ``tools=`` becomes a tool, as with ``@agents.tool``."""
    if _is_python_tool(tool) or not callable(tool):
        return tool
    authoring = importlib.import_module("mistralai.vibe_agents.sdk.authoring.tool")
    return authoring.authored_tool(tool)


def _with_handler(tool: Any, handler: Callable[..., Any]) -> Any:
    """A copy of ``tool`` that runs ``handler``: same name, description, schema and hints for the model.

    Written in the copy's ``__dict__``, as the Agents SDK builds a tool: a tool can't be rebuilt with a
    handler that is not a module-level function.
    """
    replaced = copy.copy(tool)
    vars(replaced).update(handler=handler, _handler_is_async=True, _context_parameter=None)
    return replaced


def _blocked(tool: str, activity: str) -> Exception:
    _note_blocked(tool)
    error: Exception = _agents_sdk().ToolError(_BLOCKED_MESSAGE.format(activity=activity))
    return error


def _blocked_handler(tool: str, activity: str) -> Callable[..., Any]:
    async def blocked(args: Any) -> Any:
        raise _blocked(tool, activity)

    return blocked


def _mock_handler(tool: Any, tool_id: str, mock: MockedTool, activity: str) -> Callable[..., Any]:
    if isinstance(mock, FromRecord):

        async def from_record_value(args: Any) -> Any:
            call = _TASK_CALL.get()
            found, value = mock.read(call.input_record) if call is not None else (False, None)
            if not found:
                raise _blocked(tool_id, activity)
            return value

        return from_record_value
    fields = list(getattr(tool.input_model, "model_fields", {}))
    by_keyword = _takes_keywords(mock, fields)

    async def mocked(args: Any) -> Any:
        result = mock(**{field: getattr(args, field) for field in fields}) if by_keyword else mock(args)
        return await result if inspect.isawaitable(result) else result

    return mocked


def _takes_keywords(mock: Callable[..., Any], fields: list[str]) -> bool:
    """Whether ``mock`` takes the tool's arguments by name (``mock_refund(order_id, amount)``), as a plain
    function tool does, rather than the arguments' model (``mock_refund(args)``)."""
    try:
        signature = inspect.signature(mock)
    except (TypeError, ValueError):
        return True
    try:
        signature.bind(**dict.fromkeys(fields))
    except TypeError:
        return False
    return True


def _agents_sdk() -> Any:
    return importlib.import_module("mistralai.agents").agents


@dataclasses.dataclass
class _Tally:
    blocked: collections.Counter[str] = dataclasses.field(default_factory=collections.Counter)
    may_write: collections.Counter[str] = dataclasses.field(default_factory=collections.Counter)


_TALLY: contextvars.ContextVar[_Tally | None] = contextvars.ContextVar("optimization_tool_calls", default=None)


@contextlib.contextmanager
def optimization_tally() -> Iterator[None]:
    """One ``optimize()``: its runs add their counted tool calls up, logged once at the end, not per run."""
    tally = _Tally()
    token = _TALLY.set(tally)
    try:
        yield
    finally:
        _TALLY.reset(token)
        log_blocked(None, tally.blocked)
        log_may_write(None, tally.may_write)


def log_counted(run_name: str | None, blocked: Mapping[str, int], may_write: Mapping[str, int]) -> None:
    """Log a run's counted tool calls, or add them to the ``optimize()`` that runs it."""
    tally = _TALLY.get()
    if tally is not None:
        tally.blocked.update(blocked)
        tally.may_write.update(may_write)
        return
    log_blocked(run_name, blocked)
    log_may_write(run_name, may_write)


def _run_name(run_name: str | None) -> dict[str, str]:
    """The log's ``run_name`` field; none for an ``optimize()``, whose total covers all its runs."""
    return {"run_name": run_name} if run_name else {}


def log_blocked(run_name: str | None, totals: Mapping[str, int]) -> None:
    if not totals:
        return
    detail = ", ".join(f"{tool} x{count}" for tool, count in sorted(totals.items()))
    # A warning, not info: the model read that these calls failed, which can change the scores.
    logger.warning(
        f"{sum(totals.values())} tool calls of the agent were not run: their tools may change data ({detail}). "
        "Name those that only read in AgentSystem(read_only_tools=[...]), or mock them with mocked_tools",
        **_run_name(run_name),
    )


def log_may_write(run_name: str | None, totals: Mapping[str, int]) -> None:
    if not totals:
        return
    detail = ", ".join(f"{tool} x{count}" for tool, count in sorted(totals.items()))
    logger.warning(
        f"{sum(totals.values())} tool calls of the agent ran, and their tools may change data ({detail}): "
        "each call did it for real. Block them with AgentSystem(allow_side_effects=False), mock them with "
        "mocked_tools, name those that only read in read_only_tools, or set allow_side_effects=True to "
        "silence this warning",
        **_run_name(run_name),
    )
