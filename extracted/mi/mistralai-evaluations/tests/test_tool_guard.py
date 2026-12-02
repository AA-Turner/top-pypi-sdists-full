"""The tool guard of ``AgentSystem`` (``_tool_guard``), on fakes of the Agents SDK classes it touches.

The fakes copy what the guard reads and writes on the Agents SDK 1.1.x objects: an ``Agent`` (a Pydantic
model whose private ``_bundle.harness`` holds the tool list), a tool from ``@agents.tool`` (attributes in its
``__dict__``), a ``Subagent`` (a slotted class), a ``PermissionPolicy``, and the approval answers.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator, Sequence
from types import SimpleNamespace
from typing import Any

import pytest
import structlog
import structlog.testing
from pydantic import BaseModel, ConfigDict, PrivateAttr

from mistralai.evaluations import AgentSystem, _tool_guard, from_record
from mistralai.evaluations.agents import CodeAgent

BLOCKED = "Not run during this optimization: this tool may change data"


class AllowApproval:
    pass


class DenyApproval:
    pass


class KeepCallbackOpen:
    pass


class ToolError(Exception):
    pass


class SdkError(Exception):
    pass


class ToolResult(BaseModel):
    text: str


# The MCP and connector mocks that ``experimental.with_mocked_tools`` got, by tool ID.
SERVER_MOCKS: dict[str, Any] = {}


def _with_mocked_tools(agent: Any, mocks: dict[str, Any]) -> Any:
    unknown = [tool_id for tool_id in mocks if not tool_id.startswith(("linear.", "connector_gmail."))]
    if unknown:
        namespace = unknown[0].partition(".")[0]
        msg = f"the agent and its subagents have no MCP server with namespace {namespace!r}"
        raise SdkError(msg)
    SERVER_MOCKS.update(mocks)
    return agent.model_copy()


@pytest.fixture(autouse=True)
def fake_agents_sdk(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    sdk = SimpleNamespace(
        AllowApproval=AllowApproval,
        DenyApproval=DenyApproval,
        KeepCallbackOpen=KeepCallbackOpen,
        ToolError=ToolError,
        SdkError=SdkError,
        ToolResult=ToolResult,
    )
    monkeypatch.setitem(sys.modules, "mistralai.agents", SimpleNamespace(agents=sdk))
    monkeypatch.setitem(
        sys.modules, "mistralai.agents.experimental", SimpleNamespace(with_mocked_tools=_with_mocked_tools)
    )
    SERVER_MOCKS.clear()
    yield
    SERVER_MOCKS.clear()


class OrderArgs(BaseModel):
    order_id: str


class Hints(BaseModel):
    read_only_hint: bool | None = None


CALLS: list[tuple[str, str]] = []


@pytest.fixture(autouse=True)
def _reset_calls() -> Iterator[None]:
    CALLS.clear()
    yield
    CALLS.clear()


class FakeTool:
    """A tool from ``@agents.tool``: its handler takes the arguments' model."""

    def __init__(self, name: str, *, read_only: bool | None = None, namespace: str = "client") -> None:
        async def handler(args: OrderArgs) -> dict[str, str]:
            CALLS.append((name, args.order_id))
            return {"status": "done for real"}

        self.name = name
        self.namespace = namespace
        self.annotations = Hints(read_only_hint=read_only)
        self.input_model = OrderArgs
        self.tool_definition = SimpleNamespace(name=name)
        self.handler = handler
        self._handler_is_async = True
        self._context_parameter: str | None = None


class FakeClientTool:
    """A client tool: the application answers it (``on_client_tool``), the agent has no handler for it."""

    def __init__(self, name: str) -> None:
        self.name = name


class FakeHarness:
    def __init__(self, tools: Sequence[Any]) -> None:
        self._tools = tuple(tools)

    @property
    def tools(self) -> tuple[Any, ...]:
        return self._tools


class FakeBundle(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    harness: FakeHarness | None


class FakeSubagent:
    __slots__ = ("_name", "_subagents", "_tools")

    def __init__(
        self, name: str, tools: Sequence[Any] | None = None, subagents: Sequence[FakeSubagent] | None = None
    ) -> None:
        self._name = name
        self._tools = None if tools is None else tuple(tools)
        self._subagents = None if subagents is None else tuple(subagents)

    @property
    def tools(self) -> tuple[Any, ...] | None:
        return self._tools

    @property
    def subagents(self) -> tuple[FakeSubagent, ...] | None:
        return self._subagents


class Rule(BaseModel):
    tools: tuple[str, ...]
    decision: str = "allow"
    denylist: tuple[str, ...] = ()
    sensitive: tuple[str, ...] = ()
    allowlist: tuple[str, ...] = ()


class Policy(BaseModel):
    default: str = "allow"
    rules: tuple[Rule, ...] = ()


class FakeSdkAgent(BaseModel):
    """An ``agents.Agent``: its tools in the private ``_bundle.harness``."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str = "support-bot"
    subagents: list[Any] = []
    permission_mode: str = "auto"
    permission_policy: Policy | None = None
    _bundle: FakeBundle = PrivateAttr()
    runs: list[dict[str, Any]] = []

    @classmethod
    def with_tools(cls, *tools: Any, **fields: Any) -> FakeSdkAgent:
        agent = cls(**fields)
        agent._bundle = FakeBundle(harness=FakeHarness(tools) if tools else None)
        return agent

    async def run(self, content: str, **options: Any) -> Any:
        self.runs.append(options)
        return SimpleNamespace(status="completed", text="done")

    async def start_session(self, **options: Any) -> Any:
        self.runs.append(options)
        return "session"


def _lookup() -> FakeTool:
    return FakeTool("lookup_order", read_only=True)


def _refund() -> FakeTool:
    return FakeTool("refund_order")


def _tools(agent: Any) -> dict[str, Any]:
    return {tool.name: tool for tool in agent._bundle.harness.tools}


async def _call(tool: Any, order_id: str = "112-1") -> Any:
    return await tool.handler(OrderArgs(order_id=order_id))


def _guarded(agent: Any, mocked_tools: dict[str, Any] | None = None, **options: Any) -> tuple[Any, Any]:
    return _tool_guard.guarded(
        agent, mocked_tools or {}, block=options.pop("block", True), activity="optimization", **options
    )


def _approval(
    tool_id: str, kind: str, *, read_only: bool | None = None, hook: str | None = None, arguments: Any = None
) -> Any:
    tool = SimpleNamespace(
        id=tool_id, name=tool_id.split(".")[-1], kind=kind, annotations=Hints(read_only_hint=read_only)
    )
    return SimpleNamespace(tool=tool, hook=hook, input=arguments or {})


# Python tools.


async def test_a_tool_that_may_write_is_stubbed_and_a_read_only_one_runs() -> None:
    evaluated, guard = _guarded(FakeSdkAgent.with_tools(_lookup(), _refund()))
    tools = _tools(evaluated)

    with _tool_guard.task_call({}) as call:
        await _call(tools["lookup_order"])
        with pytest.raises(ToolError, match=BLOCKED):
            await _call(tools["refund_order"])

    assert CALLS == [("lookup_order", "112-1")]
    assert dict(call.blocked) == {"client.refund_order": 1}
    assert guard.stubbed == {"client.refund_order"}


async def test_the_stub_keeps_what_the_model_sees_of_the_tool() -> None:
    refund = _refund()
    stub = _tools(_guarded(FakeSdkAgent.with_tools(refund))[0])["refund_order"]

    assert (stub.name, stub.namespace, stub.input_model, stub.annotations) == (
        refund.name,
        refund.namespace,
        refund.input_model,
        refund.annotations,
    )
    assert stub._context_parameter is None


def test_nothing_to_do_returns_the_agent_itself() -> None:
    agent = FakeSdkAgent.with_tools(_refund())

    assert _guarded(agent, block=False) == (agent, None)


async def test_a_mock_answers_in_place_of_the_tool_by_keyword_or_with_the_arguments_model() -> None:
    def by_keyword(order_id: str) -> dict[str, str]:
        return {"mocked": order_id}

    async def by_model(args: OrderArgs) -> dict[str, str]:
        return {"mocked": args.order_id}

    for mock in (by_keyword, by_model):
        evaluated, _ = _guarded(FakeSdkAgent.with_tools(_refund()), {"refund_order": mock})
        assert await _call(_tools(evaluated)["refund_order"]) == {"mocked": "112-1"}
    assert CALLS == []


async def test_a_mock_runs_in_place_of_the_tool_even_without_blocking() -> None:
    evaluated, guard = _guarded(
        FakeSdkAgent.with_tools(_refund()), {"refund_order": lambda order_id: "mocked"}, block=False
    )

    assert await _call(_tools(evaluated)["refund_order"]) == "mocked"
    assert guard is None
    assert CALLS == []


async def test_from_record_answers_with_the_records_value_or_blocks_without_one() -> None:
    evaluated, _ = _guarded(FakeSdkAgent.with_tools(_refund()), {"refund_order": from_record("fixtures.refund")})
    refund = _tools(evaluated)["refund_order"]

    with _tool_guard.task_call({"fixtures": {"refund": {"status": "pending"}}}) as call:
        assert await _call(refund) == {"status": "pending"}
    assert dict(call.blocked) == {}
    with _tool_guard.task_call({"fixtures": {}}) as call, pytest.raises(ToolError, match=BLOCKED):
        await _call(refund)
    assert dict(call.blocked) == {"client.refund_order": 1}
    assert CALLS == []


def test_a_mock_for_a_tool_the_agent_lacks_is_refused() -> None:
    with pytest.raises(ValueError, match="send_email is not a Python tool of agent 'support-bot'"):
        _guarded(FakeSdkAgent.with_tools(_refund()), {"send_email": lambda order_id: {}})


async def test_the_users_agent_is_not_changed() -> None:
    refund = _refund()
    agent = FakeSdkAgent.with_tools(refund)

    evaluated, _ = _guarded(agent, {"refund_order": lambda order_id: "mocked"})

    assert evaluated is not agent
    assert agent.permission_mode == "auto"
    assert _tools(agent) == {"refund_order": refund}
    assert await _call(refund) == {"status": "done for real"}


async def test_read_only_tools_let_the_python_tools_the_user_names_run() -> None:
    evaluated, guard = _guarded(FakeSdkAgent.with_tools(_refund()), read_only_tools=["client.refund_*"])

    await _call(_tools(evaluated)["refund_order"])

    assert CALLS == [("refund_order", "112-1")]
    assert guard.stubbed == frozenset()


async def test_an_agent_without_tools_of_its_own_is_guarded_through_its_subagents() -> None:
    agent = FakeSdkAgent.with_tools(subagents=[FakeSubagent("refunds", tools=[_refund()])])

    evaluated, guard = _guarded(agent)

    assert evaluated._bundle.harness is None
    assert guard.stubbed == {"client.refund_order"}


# Subagents.


async def test_the_subagents_tools_are_replaced_and_inherited_ones_stay_inherited() -> None:
    refund = _refund()
    nested_tools = (FakeTool("send_email"),)
    nested = FakeSubagent("nested", tools=nested_tools)
    agent = FakeSdkAgent.with_tools(
        _lookup(), subagents=[FakeSubagent("refunds", tools=[refund], subagents=[nested]), FakeSubagent("helper")]
    )

    evaluated, guard = _guarded(agent)
    copied_refunds, copied_helper = evaluated.subagents

    with _tool_guard.task_call({}) as call:
        for tool in (copied_refunds.tools[0], copied_refunds.subagents[0].tools[0]):
            with pytest.raises(ToolError, match=BLOCKED):
                await _call(tool)
    assert dict(call.blocked) == {"client.refund_order": 1, "client.send_email": 1}
    assert CALLS == []
    assert nested.tools == nested_tools
    assert copied_helper.tools is None
    assert copied_helper.subagents is None
    assert agent.subagents[0].tools == (refund,)
    assert guard.stubbed == {"client.refund_order", "client.send_email"}


# MCP and connector mocks.


async def test_an_mcp_or_connector_mock_goes_to_with_mocked_tools_and_its_call_runs_uncounted() -> None:
    _, guard = _guarded(
        FakeSdkAgent.with_tools(_refund()),
        {"refund_order": lambda order_id: "mocked", "linear.create_issue": lambda title: {"id": "ISSUE-1"}},
    )
    answer = guard.on_approval(None)

    with _tool_guard.task_call({}) as call:
        mocked = await answer(None, _approval("linear.create_issue", "mcp"))
        real = await answer(None, _approval("linear.delete_issue", "mcp"))

    assert set(SERVER_MOCKS) == {"linear.create_issue"}
    assert isinstance(mocked, AllowApproval)
    assert isinstance(real, DenyApproval)
    assert dict(call.blocked) == {"linear.delete_issue": 1}


async def test_an_mcp_mock_takes_the_arguments_by_name_or_as_one_dict() -> None:
    _guarded(
        FakeSdkAgent.with_tools(_refund()),
        {
            "linear.create_issue": lambda title: {"title": title},
            "connector_gmail.send_email": lambda arguments: f"sent to {arguments['to']}",
        },
        block=False,
    )

    assert await SERVER_MOCKS["linear.create_issue"]({"title": "Login fails"}) == {"title": "Login fails"}
    assert await SERVER_MOCKS["connector_gmail.send_email"]({"to": "a@b.c", "body": "hi"}) == "sent to a@b.c"


async def test_an_mcp_mock_by_name_ignores_extra_arguments_and_defaults_omitted_ones() -> None:
    def create_issue(title: str, description: str = "") -> dict[str, str]:
        return {"title": title, "description": description}

    def update_issue(**arguments: Any) -> dict[str, Any]:
        return arguments

    _guarded(
        FakeSdkAgent.with_tools(_refund()),
        {"linear.create_issue": create_issue, "linear.update_issue": update_issue},
        block=False,
    )

    assert await SERVER_MOCKS["linear.create_issue"]({"title": "Login fails", "team": "OBS"}) == {
        "title": "Login fails",
        "description": "",
    }
    assert await SERVER_MOCKS["linear.update_issue"]({"id": "ISSUE-1", "team": "OBS"}) == {
        "id": "ISSUE-1",
        "team": "OBS",
    }


async def test_an_mcp_mocks_result_is_sent_as_a_tool_result_or_as_json() -> None:
    class Issue(BaseModel):
        id: str

    results: dict[str, Any] = {
        "linear.a": "text",
        "linear.b": ToolResult(text="kept"),
        "linear.c": Issue(id="ISSUE-1"),
        "linear.d": ["ISSUE-1", "ISSUE-2"],
    }
    _guarded(
        FakeSdkAgent.with_tools(_refund()),
        {tool_id: (lambda value: lambda: value)(value) for tool_id, value in results.items()},
        block=False,
    )

    assert await SERVER_MOCKS["linear.a"]({}) == "text"
    assert await SERVER_MOCKS["linear.b"]({}) == ToolResult(text="kept")
    assert await SERVER_MOCKS["linear.c"]({}) == {"id": "ISSUE-1"}
    assert await SERVER_MOCKS["linear.d"]({}) == '["ISSUE-1", "ISSUE-2"]'


async def test_an_mcp_mock_from_record_answers_with_the_records_value_or_blocks_without_one() -> None:
    _guarded(FakeSdkAgent.with_tools(_refund()), {"linear.create_issue": from_record("fixtures.issue")}, block=False)
    mock = SERVER_MOCKS["linear.create_issue"]

    with _tool_guard.task_call({"fixtures": {"issue": {"id": "ISSUE-9"}}}) as call:
        assert await mock({"title": "Login fails"}) == {"id": "ISSUE-9"}
    assert dict(call.blocked) == {}
    with _tool_guard.task_call({"fixtures": {}}) as call, pytest.raises(ToolError, match=BLOCKED):
        await mock({"title": "Login fails"})
    assert dict(call.blocked) == {"linear.create_issue": 1}


def test_an_mcp_mock_the_agents_sdk_refuses_is_a_value_error() -> None:
    with pytest.raises(ValueError, match="mocked_tools: .*no MCP server with namespace 'trackr'"):
        _guarded(FakeSdkAgent.with_tools(_refund()), {"trackr.create_issue": lambda title: "x"})


def test_an_mcp_mock_needs_an_agents_sdk_with_with_mocked_tools(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "mistralai.agents.experimental", SimpleNamespace())

    with pytest.raises(ImportError, match="linear.create_issue needs an Agents SDK that can mock MCP"):
        _guarded(FakeSdkAgent.with_tools(_refund()), {"linear.create_issue": lambda title: "x"})


# Approvals: MCP servers, connectors, client tools, built-ins.


async def test_an_mcp_or_connector_tool_runs_only_when_it_declares_read_only() -> None:
    _, guard = _guarded(FakeSdkAgent.with_tools(_refund()))
    answer = guard.on_approval(None)

    with _tool_guard.task_call({}) as call:
        writes = await answer(None, _approval("linear.create_issue", "mcp"))
        reads = await answer(None, _approval("gmail.search_emails", "connector", read_only=True))
        builtin = await answer(None, _approval("file_system.bash", "builtin"))
        stubbed = await answer(None, _approval("client.refund_order", "python"))

    assert isinstance(writes, DenyApproval)
    assert isinstance(reads, AllowApproval)
    assert isinstance(builtin, AllowApproval)
    assert isinstance(stubbed, AllowApproval)  # The stub runs: it tells the model why and counts the call.
    assert dict(call.blocked) == {"linear.create_issue": 1}


async def test_a_client_tool_that_may_write_is_refused_before_on_client_tool_sees_it() -> None:
    evaluated, guard = _guarded(FakeSdkAgent.with_tools(FakeClientTool("send_sms")))
    answer = guard.on_approval(None)

    with _tool_guard.task_call({}) as call:
        writes = await answer(None, _approval("client.send_sms", "client"))
        reads = await answer(None, _approval("client.read_sms", "client", read_only=True))

    assert isinstance(_tools(evaluated)["send_sms"], FakeClientTool)
    assert isinstance(writes, DenyApproval)
    assert isinstance(reads, AllowApproval)
    assert dict(call.blocked) == {"client.send_sms": 1}


async def test_read_only_tools_let_the_mcp_tools_the_user_names_run() -> None:
    _, guard = _guarded(FakeSdkAgent.with_tools(_refund()), read_only_tools=["search_*"])
    answer = guard.on_approval(None)

    with _tool_guard.task_call({}) as call:
        reads = await answer(None, _approval("linear.search_issues", "mcp"))
        writes = await answer(None, _approval("linear.create_issue", "mcp"))

    assert isinstance(reads, AllowApproval)
    assert isinstance(writes, DenyApproval)
    assert dict(call.blocked) == {"linear.create_issue": 1}


async def test_the_tasks_on_approval_answers_only_the_calls_the_guard_lets_through() -> None:
    _, guard = _guarded(FakeSdkAgent.with_tools(_refund()))
    asked: list[str] = []

    async def on_approval(ctx: Any, request: Any) -> str:
        asked.append(request.tool.id)
        return "the task's answer"

    answer = guard.on_approval(on_approval)
    with _tool_guard.task_call({}):
        reads = await answer(None, _approval("gmail.search_emails", "connector", read_only=True))
        writes = await answer(None, _approval("linear.create_issue", "mcp"))

    assert reads == "the task's answer"
    assert isinstance(writes, DenyApproval)
    assert asked == ["gmail.search_emails"]


async def test_a_call_the_author_or_a_hook_asks_about_still_waits_for_a_person() -> None:
    read = _approval("gmail.search_emails", "connector", read_only=True)
    hooked = _approval("gmail.search_emails", "connector", read_only=True, hook="audit")

    _, guard = _guarded(FakeSdkAgent.with_tools(_refund()))
    assert isinstance(await guard.on_approval(None)(None, read), AllowApproval)
    assert isinstance(await guard.on_approval(None)(None, hooked), KeepCallbackOpen)

    _, asking = _guarded(FakeSdkAgent.with_tools(_refund(), permission_mode="ask"))
    assert isinstance(await asking.on_approval(None)(None, read), KeepCallbackOpen)


# Permission mode and policy.


def test_an_agent_without_a_policy_asks_for_every_approval_in_the_copy() -> None:
    evaluated, guard = _guarded(FakeSdkAgent.with_tools(_refund()))

    assert evaluated.permission_mode == "ask"
    assert guard.asks is False


def test_a_policy_is_rewritten_so_that_what_it_allows_asks() -> None:
    policy = Policy(
        default="allow",
        rules=(
            Rule(tools=("client.lookup_order",), decision="deny"),
            Rule(tools=("files.*",), allowlist=('*"/tmp/*',)),
            Rule(tools=("gmail.*",), decision="ask"),
        ),
    )

    evaluated, guard = _guarded(FakeSdkAgent.with_tools(_refund(), permission_policy=policy))

    rewritten = evaluated.permission_policy
    assert rewritten.default == "ask"
    assert [(rule.decision, rule.allowlist) for rule in rewritten.rules] == [("deny", ()), ("ask", ()), ("ask", ())]
    assert guard.policy == policy


async def test_a_call_the_authors_policy_asks_about_still_asks() -> None:
    policy = Policy(default="allow", rules=(Rule(tools=("gmail.*",), decision="ask"),))
    _, guard = _guarded(FakeSdkAgent.with_tools(_refund(), permission_policy=policy))
    answer = guard.on_approval(None)

    asked = await answer(None, _approval("gmail.search_emails", "connector", read_only=True))
    allowed = await answer(None, _approval("drive.search", "connector", read_only=True))

    assert isinstance(asked, KeepCallbackOpen)
    assert isinstance(allowed, AllowApproval)


# The wiring in AgentSystem and CodeAgent.


@pytest.mark.parametrize(
    ("allow_side_effects", "optimizing", "blocks", "watches"),
    [
        (None, False, False, False),
        (None, True, False, True),
        (False, False, True, False),
        (False, True, True, False),
        (True, False, False, False),
        (True, True, False, False),
    ],
)
def test_allow_side_effects_sets_when_tools_are_blocked_or_counted(
    allow_side_effects: bool | None, optimizing: bool, blocks: bool, watches: bool
) -> None:
    system = AgentSystem(agent=FakeSdkAgent.with_tools(_refund()), allow_side_effects=allow_side_effects)
    if optimizing:
        system = system._checked_for_search({})

    assert system._blocks_side_effects is blocks
    assert system._watches_side_effects is watches
    guard = system._guarded(FakeSdkAgent.with_tools(_refund()))._guard
    assert (guard is not None) is (blocks or watches)
    assert guard is None or guard.watch is watches


async def test_a_watched_tool_that_may_write_runs_and_is_counted() -> None:
    evaluated, guard = _guarded(FakeSdkAgent.with_tools(_lookup(), _refund()), block=False, watch=True)
    tools = _tools(evaluated)
    answer = guard.on_approval(None)

    with _tool_guard.task_call({}) as call:
        refund = await answer(None, _approval("client.refund_order", "python"))
        lookup = await answer(None, _approval("client.lookup_order", "python"))
        create = await answer(None, _approval("linear.create_issue", "connector"))
        search = await answer(None, _approval("linear.search_issues", "connector", read_only=True))
        assert await _call(tools["refund_order"]) == {"status": "done for real"}

    assert evaluated.permission_mode == "ask"
    assert all(isinstance(a, AllowApproval) for a in (refund, lookup, create, search))
    assert CALLS == [("refund_order", "112-1")]
    assert dict(call.may_write) == {"client.refund_order": 1, "linear.create_issue": 1}
    assert not call.blocked
    assert call.metadata() == {"may_write_tool_calls": {"client.refund_order": 1, "linear.create_issue": 1}}


async def test_a_watched_call_goes_to_the_tasks_own_approval_and_counts_only_once_allowed() -> None:
    _, guard = _guarded(FakeSdkAgent.with_tools(_refund()), block=False, watch=True)

    def on_approval(ctx: Any, request: Any) -> Any:
        return AllowApproval() if request.tool.id == "linear.create_issue" else DenyApproval()

    answer = guard.on_approval(on_approval)
    with _tool_guard.task_call({}) as call:
        assert isinstance(await answer(None, _approval("linear.create_issue", "connector")), AllowApproval)
        assert isinstance(await answer(None, _approval("linear.delete_issue", "connector")), DenyApproval)

    assert dict(call.may_write) == {"linear.create_issue": 1}


def test_watching_an_agent_whose_tools_cant_be_reached_runs_it_as_is() -> None:
    agent: Any = FakeSdkAgent.with_tools(_refund())
    agent._bundle = SimpleNamespace(harness=SimpleNamespace(tools=()))  # an Agents SDK without ``_tools``

    assert _tool_guard.guarded(agent, {}, block=False, watch=True, activity="optimization") == (agent, None)


async def test_the_task_runs_the_guarded_copy_with_the_guard_answering_its_approvals() -> None:
    system = AgentSystem(
        agent=FakeSdkAgent.with_tools(_refund()), mocked_tools={"refund_order": lambda order_id: "mocked"}
    )._checked_for_search({})
    asked: list[str] = []

    def on_approval(ctx: Any, request: Any) -> str:
        asked.append(request.tool.id)
        return "the task's answer"

    agent = system._guarded(FakeSdkAgent.with_tools(_refund()))
    await agent.run("Refund my order", on_approval=on_approval)
    await agent.start_session(on_approval=on_approval)

    assert isinstance(agent, CodeAgent)
    assert await _call(_tools(agent.agent)["refund_order"]) == "mocked"
    for options in agent.agent.runs:
        answer = await options["on_approval"](None, _approval("gmail.search_emails", "connector", read_only=True))
        assert answer == "the task's answer"
    assert asked == ["gmail.search_emails", "gmail.search_emails"]


async def test_a_run_that_blocks_nothing_passes_the_tasks_options_through() -> None:
    def on_approval(ctx: Any, request: Any) -> None:
        return None

    agent = AgentSystem(agent=FakeSdkAgent.with_tools(_refund()))._guarded(FakeSdkAgent.with_tools(_refund()))
    await agent.run("Hello", on_approval=on_approval)

    assert agent.agent.runs == [{"on_approval": on_approval}]


@pytest.mark.parametrize("method", ["session", "get_session", "create_session", "load_session"])
async def test_a_session_the_guard_did_not_start_is_refused_while_side_effects_are_blocked(method: str) -> None:
    system = AgentSystem(agent=FakeSdkAgent.with_tools(_refund()))
    guarded = system.model_copy(update={"allow_side_effects": False})._guarded(FakeSdkAgent.with_tools(_refund()))
    watched = system._checked_for_search({})._guarded(FakeSdkAgent.with_tools(_refund()))
    unguarded = system._guarded(FakeSdkAgent.with_tools(_refund()))

    with pytest.raises(RuntimeError, match=rf"ctx.agent.{method}\(\) can't be used"):
        getattr(guarded, method)("session-1")
    for agent in (watched, unguarded):
        with pytest.raises(AttributeError):  # The fake agent has no sessions: reached, not refused.
            getattr(agent, method)


async def test_an_agent_that_refuses_every_call_keeps_refusing_them() -> None:
    evaluated, guard = _guarded(FakeSdkAgent.with_tools(_lookup(), permission_mode="deny"))
    answer = guard.on_approval(lambda ctx, request: "the task's answer")

    assert evaluated.permission_mode == "deny"
    for request in (
        _approval("file_system.bash", "builtin"),
        _approval("client.lookup_order", "python"),
        _approval("gmail.search_emails", "connector", read_only=True),
    ):
        assert isinstance(await answer(None, request), DenyApproval)


def test_an_optimization_logs_its_runs_counted_calls_once_at_the_end() -> None:
    with structlog.testing.capture_logs() as logs, _tool_guard.optimization_tally():
        _tool_guard.log_counted("gen1", {}, {"client.refund_order": 2})
        _tool_guard.log_counted("gen2", {"linear.create_issue": 1}, {"client.refund_order": 1})
        assert logs == []

    events = [(log["log_level"], str(log["event"])) for log in logs]
    assert len(events) == 2
    assert events[0][0] == "warning"
    assert "1 tool calls of the agent were not run" in events[0][1]
    assert events[1][0] == "warning"
    assert "3 tool calls of the agent ran" in events[1][1]
    assert "(client.refund_order x3)" in events[1][1]


def test_a_run_outside_an_optimization_logs_its_counted_calls_itself() -> None:
    with structlog.testing.capture_logs() as logs:
        _tool_guard.log_counted("run", {}, {"client.refund_order": 1})

    assert [log["run_name"] for log in logs] == ["run"]


async def test_read_only_tools_match_by_id_when_the_approval_has_no_name() -> None:
    _, guard = _guarded(FakeSdkAgent.with_tools(_refund()), read_only_tools=["linear.search_*"])
    answer = guard.on_approval(None)
    request = _approval("linear.search_issues", "mcp")
    request.tool.name = None

    assert isinstance(await answer(None, request), AllowApproval)
