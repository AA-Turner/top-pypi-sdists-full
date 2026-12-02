"""Evaluate Agents SDK agents.

:class:`AgentSystem` is the system of a run when the thing under test is an agent::

    system = AgentSystem(agent=agent)                                    # an Agent from code, as is
    system = AgentSystem(agent=agent, overrides={"temperature": 0.0})    # a variant of it
    system = AgentSystem(agent="support-bot")                            # a deployed managed agent
    system = AgentSystem(agent=build_agent, overrides={"lookup_order_description": "..."})  # built per run

The task runs ``ctx.agent``: the agent with the overrides applied, whose ``run`` returns the completed
turn or raises ``AgentTurnError``, so a turn that did not complete fails its record. The run's system has
``kind="agent"``, the overrides as ``params`` (what varies, compared and optimized) and the agent as
evaluated as ``spec`` (its config as the Agents SDK serializes it and, when it exists, the managed
agent it refers to), so AI Studio can show it and link to it.

The Agents SDK (``mistralai-agents``) is not a dependency of this package. An agent from code is
used through its own methods; the SDK is imported only to reach a deployed agent.
"""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import importlib
import importlib.util
import inspect
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from dataclasses import dataclass
from http import HTTPMethod
from typing import Annotated, Any

import structlog
from pydantic import BaseModel, ConfigDict, PrivateAttr, StringConstraints, field_validator, model_validator
from pydantic.types import JsonValue

from mistralai.evaluations import _agent_snapshot, _http, _tool_guard
from mistralai.evaluations._agent_builder import AgentBuilder, missing_agent_attributes
from mistralai.evaluations._api import AGENTS_API_PREFIX, _authenticates_requests
from mistralai.evaluations.execution import _uses_context_style
from mistralai.evaluations.models import System, TaskContext
from mistralai.evaluations.optimization.search_space import Scalar, Tunable

logger = structlog.get_logger(__name__)

# The name the Agents SDK gives an agent built without one: it identifies no managed agent.
_SDK_DEFAULT_AGENT_NAME = "default_agent"
_CONTROL_PLANE_TIMEOUT_SECONDS = 10.0
_INSTALL_HINT = "Install the Agents SDK (`pip install mistralai-agents`) to evaluate a deployed agent"
_UPGRADE_COMMAND = "pip install -U mistralai-agents"
_UPGRADE_HINT = (
    "The installed Agents SDK can't run this deployed agent for mistralai-evaluations: "
    f"upgrade it (`{_UPGRADE_COMMAND}`)"
)
_CLIENT_UPGRADE_HINT = (
    "Evaluating an agent with credentials other than an API key (a service-account token, or the "
    "identity of the user a workflow runs on behalf of) needs mistralai-agents>=1.1.0rc14, 1.1.0 or "
    f"later recommended: upgrade it (`{_UPGRADE_COMMAND}`)"
)
# The API key an Agents SDK client requires, never sent: the HTTP client's request hook replaces it.
_SET_BY_REQUEST_HOOK = "set-by-request-hook"


class AgentSystem(BaseModel):
    """The system of a run that evaluates an agent.

    ``agent`` is an Agents SDK ``Agent`` from your code, a function of your code that builds one, or the
    name or id of a deployed managed agent. ``overrides`` changes some of its settings for this run only;
    nothing is created or changed on the agent. In ``evaluation.optimize()``, wrap the values to search in
    ``Tunable``::

        AgentSystem(agent=agent, overrides={"instructions": Tunable(agent.instructions)})

    A function reaches what an ``Agent`` can't change once built, such as its tools' descriptions and its
    skills: the overrides are its parameters, and the run calls it with their values to build the agent it
    evaluates (once per candidate in ``optimize()``). It takes keyword parameters, or one parameter typed
    as a Pydantic model or a dataclass, built from the values; parameters not in ``overrides`` keep their
    defaults::

        def build_agent(*, lookup_order_description: str = "Get the status of an order.") -> agents.Agent:
            tool = agents.tool(lookup_order, description=lookup_order_description)
            return agents.Agent(name="support-bot", tools=[tool], ...)

        AgentSystem(agent=build_agent, overrides={"lookup_order_description": Tunable("Get the status of an order.")})

    ``params`` describes the run beyond the agent (``{"harness": "unified", "sandbox": "mistral"}``): the
    run records it with the overrides as the system's ``params``, so runs compare on both. A setting of the
    agent goes in ``overrides``, not ``params``.

    ``name`` defaults to the agent's name (for a function, the name of the agent it builds).

    Side effects: ``optimize()`` runs the agent a few hundred times, and a tool that refunds, sends an email
    or creates a ticket does it for real on each call. A tool may change data unless it declares
    ``read_only_hint=True`` (``agents.ToolAnnotations``, or ``readOnlyHint`` for an MCP server's tool) or is a
    built-in tool of the agent's sandbox. ``allow_side_effects`` sets what happens to its calls, for every
    tool of the agent and of its subagents (Python tools, MCP servers, connectors):

    - ``None`` (default): they run. In ``optimize()``, the generation's metadata counts them
      (``may_write_tool_calls``) and a warning at the end lists their tools.
    - ``False``: they don't run, in ``run()`` and ``optimize()``: the model reads that the tool did not run,
      and the generation's metadata counts the call (``blocked_tool_calls``).
    - ``True``: they run, uncounted.

    ``mocked_tools`` answers a tool of the agent in its place, so the model gets a plausible result without
    the tool running: a function called like the tool's own, or ``from_record("<path>")``, the value at that
    path in the record the task runs (the call is blocked when the record has none). A mocked tool never runs,
    in ``run()`` too. A Python tool is named by its name, a tool of an MCP server or a connector by its ID,
    ``<namespace>.<name>`` (it needs ``mistralai-agents`` with ``experimental.with_mocked_tools``)::

        AgentSystem(agent=build_agent, mocked_tools={
            "refund_order": mock_refund,                       # def mock_refund(order_id: str, amount: float)
            "lookup_order": from_record("fixtures.order"),
            "connector_linear.create_issue": mock_issue,       # def mock_issue(title: str, description: str)
        })

    ``read_only_tools`` names tools that only read but don't declare it, often those of a third-party MCP
    server: they are neither blocked nor counted. Give a tool's name or ID, ``*`` matching any characters::

        AgentSystem(agent=build_agent, read_only_tools=["search_issues", "drive.get_*"])

    A deployed agent's tools run on the platform, which tells neither what they are nor whether they write:
    they can be neither blocked, mocked nor counted, and ``optimize()`` warns before running it unless
    ``allow_side_effects=True``.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)

    agent: Any
    overrides: dict[str, Scalar | Tunable] = {}
    params: dict[str, Scalar] = {}
    name: Annotated[str, StringConstraints(max_length=100)] = ""
    mocked_tools: dict[str, Any] = {}
    allow_side_effects: bool | None = None
    read_only_tools: list[str] = []
    # Set on the systems ``optimize()`` runs: with ``allow_side_effects=None``, their tool calls that may change
    # data are counted.
    _optimizing: bool = PrivateAttr(default=False)
    # Control plane answers, per server and agent: shared by the variants of an optimization (one lookup,
    # not one per candidate), and kept apart when the same AgentSystem is used against two servers.
    _lookups: dict[tuple[str, str, str], Any] = PrivateAttr(default_factory=dict)

    @field_validator("agent")
    @classmethod
    def _check_agent(cls, value: Any) -> Any:
        if isinstance(value, str):
            if not value.strip():
                msg = "AgentSystem(agent=...) needs an Agent or the name or id of a deployed agent"
                raise ValueError(msg)
            return value
        missing = missing_agent_attributes(value)
        if not missing:
            return value
        if callable(value) and not isinstance(value, type):
            AgentBuilder.of(value)  # Refuses a function whose parameters can't be read.
            return value
        msg = (
            f"AgentSystem(agent=...) expects an Agents SDK Agent, a function that builds one, or a deployed "
            f"agent name or id, got {type(value).__name__} (missing {', '.join(missing)})"
        )
        raise TypeError(msg)

    @model_validator(mode="after")
    def _check_side_effects(self) -> AgentSystem:
        _tool_guard.check_mocked_tools(self.mocked_tools)
        if any(not pattern.strip() for pattern in self.read_only_tools):
            msg = "read_only_tools: a tool name can't be empty"
            raise ValueError(msg)
        if not self.is_deployed:
            return self
        if self.read_only_tools:
            msg = (
                "read_only_tools can't apply to a deployed agent's tools: they run on the platform. "
                "Evaluate the agent from code to choose which of its tools run"
            )
            raise ValueError(msg)
        if self.mocked_tools:
            msg = (
                "mocked_tools can't mock a deployed agent's tools: they run on the platform. "
                "Evaluate the agent from code to mock its tools"
            )
            raise ValueError(msg)
        if self.allow_side_effects is False:
            msg = (
                "allow_side_effects=False can't block a deployed agent's tools: they run on the platform, which "
                "doesn't tell which ones change data. Evaluate the agent from code to block them"
            )
            raise ValueError(msg)
        return self

    @model_validator(mode="after")
    def _check_overrides_and_name(self) -> AgentSystem:
        _check_override_keys(self.agent, set(self.overrides))
        _check_param_keys(self.agent, set(self.params), set(self.overrides))
        if not self.name and self._builder is None:
            # A function's agent is named when the run builds it (``resolve``).
            self.name = (self.agent if self.is_deployed else str(self.agent.name))[:100]
        return self

    @property
    def is_deployed(self) -> bool:
        return isinstance(self.agent, str)

    @property
    def _builder(self) -> AgentBuilder | None:
        """How the run builds the agent when ``agent`` is a function; None for an Agent or a deployed agent."""
        return AgentBuilder.of_agent(self.agent)

    def _checked_for_search(self, seed: Mapping[str, Scalar]) -> AgentSystem:
        """This system as ``optimize()`` searches it, checked first: a function builds the seed agent once, so
        an agent it can't build fails before the first candidate, and the system is named after it."""
        name = self.name
        builder = self._builder
        if builder is not None:
            agent = builder.build(seed)
            name = name or str(agent.name)[:100]
        searched = self.model_copy(update={"name": name})
        searched._lookups = self._lookups
        searched._optimizing = True
        return searched

    def _check_side_effects_for_search(self, planned_turns: int | None) -> None:
        """Warn before optimizing a deployed agent without ``allow_side_effects=True``: nothing can keep its
        tools from changing data, on each of the ``planned_turns`` turns (None when the algorithm can't tell)."""
        if not self.is_deployed or self.allow_side_effects:
            return
        turns = (
            f"about {planned_turns} turns"
            if planned_turns is not None
            else "one turn per candidate, record and generation"
        )
        logger.warning(
            f"optimize() runs deployed agent {self.name!r} {turns}, and its tools run on the platform: they "
            "can't be blocked, mocked nor counted, so any that changes data does it on each turn. Evaluate the "
            "agent from code to block or mock them, or set AgentSystem(allow_side_effects=True) to silence this "
            "warning"
        )

    def with_overrides(self, overrides: Mapping[str, Scalar], *, name: str | None = None) -> AgentSystem:
        """This agent with ``overrides`` (concrete values) in place of the declared ones."""
        variant = AgentSystem(
            agent=self.agent,
            overrides=dict(overrides),
            params=self.params,
            name=name or self.name,
            mocked_tools=self.mocked_tools,
            allow_side_effects=self.allow_side_effects,
            read_only_tools=self.read_only_tools,
        )
        variant._lookups = self._lookups
        variant._optimizing = self._optimizing
        return variant

    @property
    def _blocks_side_effects(self) -> bool:
        """Whether the agent's tools that may change data are kept from running in this run."""
        return self.allow_side_effects is False

    @property
    def _watches_side_effects(self) -> bool:
        """Whether the agent's tool calls that may change data run counted, for ``optimize()``'s warning."""
        return self.allow_side_effects is None and self._optimizing

    def _guarded(self, agent: Any) -> CodeAgent:
        """``ctx.agent`` for ``agent``, an agent from code: with its mocked tools, and its tools that may
        change data blocked or counted, as ``allow_side_effects`` says."""
        activity = "optimization" if self._optimizing else "evaluation"
        guarded, guard = _tool_guard.guarded(
            agent,
            self.mocked_tools,
            block=self._blocks_side_effects,
            activity=activity,
            read_only_tools=self.read_only_tools,
            watch=self._watches_side_effects,
        )
        return CodeAgent(guarded, guard)

    async def resolve(self, *, control_plane: ControlPlane | None) -> ResolvedAgent:
        """Build the agent the task runs and the system the run records.

        ``control_plane`` is where managed agents are looked up: a code agent is linked to the deployed
        agent of the same name, a deployed agent is fetched from it. None for a run that is not saved
        in AI Studio.
        """
        tunables = sorted(key for key, value in self.overrides.items() if isinstance(value, Tunable))
        if tunables:
            msg = (
                f"Tunable overrides ({', '.join(tunables)}) are searched by evaluation.optimize(); "
                "evaluation.run() needs concrete values"
            )
            raise ValueError(msg)
        overrides: dict[str, Scalar] = {k: v for k, v in self.overrides.items() if not isinstance(v, Tunable)}
        builder = self._builder
        if self.is_deployed:
            resolved = await _resolve_deployed_agent(
                self.name,
                self.agent,
                overrides,
                params=set(self.params),
                control_plane=control_plane,
                lookups=self._lookups,
            )
        elif builder is not None:
            resolved = await _resolve_built_agent(
                self.name, builder, overrides, control_plane=control_plane, lookups=self._lookups
            )
            resolved = dataclasses.replace(resolved, agent=self._guarded(resolved.agent.agent))
        else:
            resolved = await _resolve_code_agent(
                self.name, self.agent, overrides, control_plane=control_plane, lookups=self._lookups
            )
            resolved = dataclasses.replace(resolved, agent=self._guarded(resolved.agent.agent))
        # The keys of ``spec.base`` tell the overrides apart from the rest of ``params``.
        system = resolved.system.model_copy(update={"params": {**self.params, **resolved.system.params}})
        return ResolvedAgent(system=system, agent=resolved.agent)


def _check_override_keys(agent: Any, keys: set[str]) -> None:
    """Refuse, when the system is declared, an override that is not a setting of an agent from code, or a
    parameter of the function that builds it.

    The Agents SDK defines the settings, so a new one can be overridden as soon as it ships. Their values
    are checked when the run starts, as the Agent validates them. A deployed agent's keys are checked when
    the run starts too (``_validate_session_overrides``): an ``AgentSystem`` is declared in workflow code, where the
    Agents SDK can't be imported (it reads the environment, which the Temporal sandbox refuses). For the same
    reason, a function is only inspected here, never called.
    """
    builder = AgentBuilder.of_agent(agent)
    if builder is not None:
        # A function's `name` parameter is one of its parameters like the others.
        builder.check_keys(keys)
        return
    if "name" in keys:
        msg = "Cannot override name: it identifies the agent. Set AgentSystem(name=...) to name the run's system"
        raise ValueError(msg)
    settings = _agent_settings(agent)
    if settings is None:
        return
    unknown = sorted(keys - settings)
    if unknown:
        kind = "a deployed agent" if isinstance(agent, str) else f"agent {agent.name!r}"
        msg = f"Cannot override {', '.join(unknown)} on {kind}: not one of its settings ({', '.join(sorted(settings))})"
        raise ValueError(msg)


def _check_param_keys(agent: Any, keys: set[str], overrides: set[str]) -> None:
    """Keep ``params`` and ``overrides`` apart: a key is in one or the other, and a setting of the agent
    is an override (applied to the agent), never a param (only recorded)."""
    both = sorted(keys & overrides)
    if both:
        msg = f"{', '.join(both)} in both params and overrides: keep each key in one of them"
        raise ValueError(msg)
    settings = _agent_settings(agent) or set()
    if AgentBuilder.of_agent(agent) is None:
        settings |= {"name"}
    misplaced = sorted(keys & settings)
    if misplaced:
        msg = f"{', '.join(misplaced)} in params: a setting of the agent goes in overrides"
        raise ValueError(msg)


def _agent_settings(agent: Any) -> set[str] | None:
    """What an override may change on an agent from code: its Agent's fields (or the parameters of the
    function that builds it), read without importing the Agents SDK. None for a deployed agent, checked
    when the run starts (``_validate_session_overrides``)."""
    if isinstance(agent, str):
        return None
    builder = AgentBuilder.of_agent(agent)
    if builder is not None:
        return builder.settings
    fields = getattr(type(agent), "model_fields", None)
    if fields is None:
        return None
    return set(fields) - {"name"}


def _session_customization() -> Any:
    """The Agents SDK's ``SessionAgentCustomization``: public in ``agents`` since 1.1.0rc17, internal before.
    None when this Agents SDK has none (mistralai-agents-sdk-alpha). Raises ``ImportError`` without one."""
    try:
        public = getattr(importlib.import_module("mistralai.agents").agents, "SessionAgentCustomization", None)
    except (ImportError, AttributeError):
        public = None
    if public is not None:
        return public
    inputs = _import_agents_sdk_module("mistralai.vibe_agents.session_workflow")
    return getattr(inputs, "SessionAgentCustomization", None)


def require_context_task(task: Any) -> None:
    """An agent is reached as ``ctx.agent``: refuse, before anything is created, a task that would never
    get it (``task(record)``, or ``task(ctx)`` without the ``TaskContext`` annotation)."""
    if _uses_context_style(task, TaskContext):
        return
    msg = (
        "An AgentSystem needs a task(ctx: TaskContext): the agent is reached as ctx.agent. "
        "Annotate the task's argument with TaskContext"
    )
    raise ValueError(msg)


@dataclass(frozen=True)
class ResolvedAgent:
    system: System  # what the run records
    agent: Any  # what the task runs, as ``ctx.agent``


async def _resolve_code_agent(
    name: str,
    agent: Any,
    overrides: dict[str, Scalar],
    *,
    control_plane: ControlPlane | None,
    lookups: dict[tuple[str, str, str], Any],
) -> ResolvedAgent:
    evaluated = _apply_overrides(agent, overrides)
    base = {key: _agent_snapshot.scalar(getattr(agent, key, None)) for key in overrides}
    return await _evaluated_code_agent(name, evaluated, overrides, base, control_plane=control_plane, lookups=lookups)


async def _resolve_built_agent(
    name: str,
    builder: AgentBuilder,
    overrides: dict[str, Scalar],
    *,
    control_plane: ControlPlane | None,
    lookups: dict[tuple[str, str, str], Any],
) -> ResolvedAgent:
    evaluated = builder.build(overrides)
    base = {key: _agent_snapshot.scalar(builder.default(key)) for key in overrides}
    return await _evaluated_code_agent(
        name or str(evaluated.name)[:100], evaluated, overrides, base, control_plane=control_plane, lookups=lookups
    )


async def _evaluated_code_agent(
    name: str,
    evaluated: Any,
    overrides: dict[str, Scalar],
    base: dict[str, JsonValue],
    *,
    control_plane: ControlPlane | None,
    lookups: dict[tuple[str, str, str], Any],
) -> ResolvedAgent:
    """The run's system and ``ctx.agent`` for ``evaluated``, an agent from code with the overrides applied.

    ``base`` holds the values the overrides replace, one entry per override, so a reader sees what changed.
    """
    managed_agent = None
    if control_plane is not None:
        key = ("managed_agent", control_plane.url, str(evaluated.name))
        if key not in lookups:
            lookups[key] = await _find_managed_agent(control_plane, str(evaluated.name))
        managed_agent = lookups[key]
    snapshot: dict[str, JsonValue] = {
        "source": "code",
        "name": str(evaluated.name),
        "config": _agent_snapshot.code_agent_config(evaluated),
        "base": base,
        "managed_agent": managed_agent,
    }
    return ResolvedAgent(
        system=System(name=name, params=dict(overrides), kind="agent", spec=snapshot),
        agent=CodeAgent(evaluated),
    )


# Settings an Agent built with its own ``completion=`` config ignores or rejects: they live in that config.
_COMPLETION_OVERRIDES = frozenset({"model", "temperature", "reasoning_effort"})


def _apply_overrides(agent: Any, overrides: Mapping[str, Scalar]) -> Any:
    """A copy of ``agent`` with ``overrides`` applied and validated like the Agent's own fields.

    The copy keeps the agent's tools and hooks; the user's agent is not modified.
    """
    if not overrides:
        return agent
    conflicting = sorted(set(overrides) & _COMPLETION_OVERRIDES)
    if conflicting and getattr(agent, "completion", None) is not None:
        msg = (
            f"Cannot override {', '.join(conflicting)} on agent {agent.name!r}: it is built with its own "
            "completion config, which sets them. Build another Agent instead"
        )
        raise ValueError(msg)
    evaluated = agent.model_copy()
    for key, value in overrides.items():
        try:
            evaluated.__pydantic_validator__.validate_assignment(evaluated, key, value)
            _check_agent_constructor_rules(agent, key, value)
        except Exception as e:
            msg = f"Invalid override {key}={value!r} for agent {agent.name!r}: {e}"
            raise ValueError(msg) from e
    return evaluated


def _check_agent_constructor_rules(agent: Any, key: str, value: Scalar) -> None:
    """Rules the Agent enforces in its constructor rather than on its fields: the temperature range.

    Uses the installed Agents SDK's own check, so a variant is refused exactly when that SDK would
    refuse to build the agent (older releases have no such check).
    """
    if key != "temperature":
        return
    try:
        types_module = importlib.import_module("mistralai.vibe_agents.sdk.authoring.types")
    except ImportError:
        return
    check_temperature = getattr(types_module, "check_temperature", None)
    if check_temperature is not None:
        check_temperature(value, owner=f"Agent {agent.name!r}")


async def _resolve_deployed_agent(
    name: str,
    reference: str,
    overrides: dict[str, Scalar],
    *,
    params: set[str],
    control_plane: ControlPlane | None,
    lookups: dict[tuple[str, str, str], Any],
) -> ResolvedAgent:
    if control_plane is None:
        msg = "A deployed agent is evaluated through AI Studio: evaluation.run() needs local=False"
        raise ValueError(msg)
    agents_sdk = _import_agents_sdk()
    key = ("detail", control_plane.url, reference)
    if key not in lookups:
        lookups[key] = await _fetch_managed_agent(control_plane, reference)
    detail: dict[str, Any] = lookups[key]
    _validate_session_overrides(reference, overrides, params)
    agent_id = str(detail["agent_id"])
    agent_name = str(detail.get("agent_name") or reference)
    if name == reference:
        # Named after the reference by default: an agent referenced by id is listed by its name, not its id.
        name = agent_name[:100]
    # By name: a built-in agent has no workspace record, so the Agents SDK can't resolve it by id.
    handle = _load_deployed_agent(agents_sdk, agent_name, control_plane)
    snapshot: dict[str, JsonValue] = {
        "source": "deployed",
        "name": agent_name,
        # The control plane record as is; the session overrides are the system's ``params``. A built-in
        # agent has no workspace record: only its catalog entry is known.
        "config": detail,
        "base": _agent_snapshot.deployed_base(detail, overrides),
        "managed_agent": {"agent_id": agent_id, "agent_name": agent_name},
    }
    return ResolvedAgent(
        system=System(name=name, params=dict(overrides), kind="agent", spec=snapshot),
        agent=DeployedAgent(handle, overrides),
    )


def _validate_session_overrides(reference: str, overrides: Mapping[str, Scalar], params: set[str]) -> None:
    """Validate the overrides as the Agents SDK's session customization, before the run starts: a key a
    session can't change, a value it rejects, or such a setting in ``params``. Done here rather than when
    the ``AgentSystem`` is declared: that happens in workflow code, where the Agents SDK can't be imported
    (it reads the environment, which the Temporal sandbox refuses)."""
    customization = _session_customization()
    if customization is None:
        raise ImportError(_UPGRADE_HINT)
    settings = set(customization.model_fields)
    unknown = sorted(set(overrides) - settings)
    if unknown:
        msg = (
            f"Cannot override {', '.join(unknown)} on a deployed agent: "
            f"not one of its settings ({', '.join(sorted(settings))})"
        )
        raise ValueError(msg)
    misplaced = sorted(params & settings)
    if misplaced:
        msg = f"{', '.join(misplaced)} in params: a setting of the agent goes in overrides"
        raise ValueError(msg)
    try:
        customization.model_validate(dict(overrides))
    except ValueError as e:
        msg = f"Invalid overrides for deployed agent {reference!r}: {e}"
        raise ValueError(msg) from e


class AgentTurnError(Exception):
    """A turn of ``ctx.agent.run()`` that did not complete (``Failed``, ``Interrupted``, ``Blocked``,
    ``Busy``, ``Running`` past its ``timeout``, or an outcome the Agents SDK doesn't know). The record
    fails: evaluators don't score it, and ``retry_failed_records()`` runs it again.

    ``turn`` is what the Agents SDK returned, to read its error or its pending callbacks.
    """

    def __init__(self, agent_name: str, turn: Any) -> None:
        self.turn = turn
        super().__init__(_turn_error_message(agent_name, turn))


# The Agents SDK's records of a turn that went through: ``Completed`` since 1.1.0rc13, ``RunResult`` before
# (whose ``run`` raises when the turn fails). Any other record of the SDK did not complete.
_COMPLETED_TURNS = ("Completed", "RunResult")
_AGENTS_SDK_RECORDS = "mistralai.vibe_agents."


def _turn_error_message(agent_name: str, turn: Any) -> str:
    state = type(turn).__name__
    if state == "Blocked":
        return (
            f"The turn of agent {agent_name!r} is blocked on a callback, such as an approval: "
            "answer it in the task, e.g. ctx.agent.run(content, on_approval=...)"
        )
    if state == "Busy":
        return f"Agent {agent_name!r} did not start the turn: another turn of its session is active"
    if state == "Failed":
        return f"The turn of agent {agent_name!r} failed: {getattr(turn, 'error', None)}"
    if state == "Interrupted":
        return f"The turn of agent {agent_name!r} was interrupted: {getattr(turn, 'cause', None)}"
    if state == "Running":
        return f"The turn of agent {agent_name!r} was still running when its timeout expired"
    return f"The turn of agent {agent_name!r} did not complete: {state}"


def _completed(agent_name: str, turn: Any) -> Any:
    """``turn``, or ``AgentTurnError`` when it did not complete.

    Told by the Agents SDK's record types, without importing the SDK (importing it configures logging for
    the process). Before 1.1.0rc13, ``run`` returns a ``RunResult`` and raises when the turn fails.
    """
    record_type = type(turn)
    if record_type.__module__.startswith(_AGENTS_SDK_RECORDS) and record_type.__name__ not in _COMPLETED_TURNS:
        raise AgentTurnError(agent_name, turn)
    if getattr(turn, "stop_reason", None) == "output_limit":
        # Completed, but cut at the model's output limit: scored as is, so say why it may look truncated.
        logger.warning("The agent's turn stopped at its output limit", agent=agent_name)
    return turn


class CodeAgent:
    """An agent from code, as ``ctx.agent`` sees it: the Agent with the run's overrides.

    ``run`` is the Agent's, except that a turn that does not complete raises ``AgentTurnError``. When the run
    blocks or counts side effects, ``run`` and ``start_session`` answer the approvals of tool calls that may
    change data (``_tool_guard``). When it blocks them, the ways to reach a session they did not start are
    refused: such a session keeps the tools and permissions it was created with. Anything else (``name``, its
    settings, setting them) is the Agent's own.
    """

    # Agent methods that bind a session the guard did not start (``create_session`` starts one with its own
    # permission mode). ``get_session``, ``create_session`` and ``load_session`` are deprecated.
    _UNGUARDED_SESSIONS = frozenset({"session", "get_session", "create_session", "load_session"})

    def __init__(self, agent: Any, guard: _tool_guard.ToolGuard | None = None) -> None:
        object.__setattr__(self, "agent", agent)
        object.__setattr__(self, "_guard", guard)

    async def run(self, content: Any, **options: Any) -> Any:
        """One turn, like ``Agent.run(content, **options)``; returns the ``Completed`` turn."""
        return _completed(str(self.agent.name), await self.agent.run(content, **self._guarded(options)))

    async def start_session(self, *args: Any, **options: Any) -> Any:
        """A session of the agent, like ``Agent.start_session``; its approvals go through the run's guard."""
        return await self.agent.start_session(*args, **self._guarded(options))

    def _guarded(self, options: dict[str, Any]) -> dict[str, Any]:
        """``options`` whose ``on_approval`` goes through the run's guard first, then the task's own
        ``on_approval``, when the run blocks or counts side effects."""
        guard: _tool_guard.ToolGuard | None = self._guard
        if guard is None:
            return options
        return {**options, "on_approval": guard.on_approval(options.get("on_approval"))}

    def __getattr__(self, name: str) -> Any:
        # Not ``agent`` itself nor dunders: copy and pickle look them up before ``__init__`` has run.
        if name in ("agent", "_guard") or name.startswith("__"):
            raise AttributeError(name)
        if name in CodeAgent._UNGUARDED_SESSIONS and self._guard is not None and not self._guard.watch:
            return _refused_session(name)
        return getattr(self.agent, name)

    def __setattr__(self, name: str, value: Any) -> None:
        setattr(self.agent, name, value)


def _refused_session(method: str) -> Callable[..., Any]:
    def refused(*args: Any, **kwargs: Any) -> Any:
        msg = (
            f"ctx.agent.{method}() can't be used while the run keeps the agent's tools from changing data: a "
            "session it did not start keeps its own tools and permissions. Use ctx.agent.run() or "
            "ctx.agent.start_session(), or AgentSystem(allow_side_effects=True)"
        )
        raise RuntimeError(msg)

    return refused


class DeployedAgent:
    """A deployed managed agent, as ``ctx.agent`` sees it: ``await ctx.agent.run(content)``.

    Each ``run`` is one session on the deployment, customized with the run's overrides, and ended once its
    turn returns: a session left open stays ``waiting`` and counts toward the agent's concurrent sessions,
    so a few runs would block the agent for its real users.
    """

    def __init__(self, handle: Any, overrides: Mapping[str, Scalar]) -> None:
        self._handle = handle
        self._customization = dict(overrides)
        # Picked now, so an incompatible Agents SDK fails before the run starts, not once per record.
        self._run_customized = _customized_session_runner(handle) if overrides else None

    @property
    def name(self) -> str:
        return str(self._handle.name)

    async def run(self, content: Any, **options: Any) -> Any:
        """One turn on the deployment, like ``Agent.run(content, **options)`` (``output_type``,
        ``on_approval``...); returns the ``Completed`` turn, or raises ``AgentTurnError``."""
        if self._run_customized is None:
            turn = await self._handle.run(content, **options)
            # ``Agent.run`` leaves its session open on a deployment. A run that raises has no record to
            # name it: that session stays open.
            await _end_session(self.name, _turn_session(self._handle, turn))
        else:
            turn = await self._run_customized(self._customization, content, options)
        return _completed(self.name, turn)


def _turn_session(handle: Any, turn: Any) -> Any:
    """The session the turn ran in, to end it; ``None`` when it is not ours to end.

    ``Busy`` names a session another run is using (a run that shares its ``idempotency_key``). A
    ``RunResult``, before Agents SDK 1.1.0rc13, names no session: that ``Agent.run`` ran its turn in
    ``async with create_session(...)``, which already ended it.
    """
    session_id = getattr(turn, "session_id", None)
    session = getattr(handle, "session", None)
    if type(turn).__name__ == "Busy" or not isinstance(session_id, str) or session is None:
        return None
    return session(session_id)


async def _end_session(agent_name: str, session: Any) -> None:
    """Cancel ``session``, which ends it and frees its slot; a cancel that fails is logged, never raised.

    Its history stays readable. Shielded: a run cut by a timeout or a cancelled task still ends its session.
    """
    if session is None:
        return
    await asyncio.shield(_cancel_session(agent_name, session))


async def _cancel_session(agent_name: str, session: Any) -> None:
    try:
        await session.cancel()
    except Exception as e:  # noqa: BLE001 - the turn ran: its result matters more than the cleanup.
        logger.warning(
            "Could not end the agent's session: it stays open and counts toward the agent's concurrent sessions",
            agent=agent_name,
            session_id=getattr(session, "id", None),
            error=str(e),
        )


_CustomizedSessionRunner = Callable[[dict[str, Scalar], Any, dict[str, Any]], Awaitable[Any]]

# What ``Agent.run`` takes that goes to ``start_session`` rather than ``session.run``. ``idempotency_key``
# goes to both, so a retried run reuses its session as well as its turn.
_SESSION_OPTIONS = frozenset({"on_approval", "on_sign_in", "on_client_tool"})
_SHARED_OPTIONS = frozenset({"idempotency_key"})


def _customized_session_runner(handle: Any) -> _CustomizedSessionRunner:
    """How this Agents SDK runs one turn in a session customized with the overrides.

    ``Agent.run`` takes no customization: the turn runs in a session started with it. Since 1.1.0rc15
    that is the public ``start_session(agent=...)`` + ``session.run``; 1.1.0rc11 and rc12 only had
    ``create_session`` and internal helpers. Raises ``ImportError`` for any other release: rc13 and
    rc14 would need more of the Agents SDK's private internals, for two release candidates.
    """
    start_session = getattr(handle, "start_session", None)
    if start_session is not None and "agent" in inspect.signature(start_session).parameters:

        async def run_in_started_session(
            customization: dict[str, Scalar], content: Any, options: dict[str, Any]
        ) -> Any:
            session_options = {k: v for k, v in options.items() if k in _SESSION_OPTIONS | _SHARED_OPTIONS}
            turn_options = {k: v for k, v in options.items() if k not in _SESSION_OPTIONS}
            session = await handle.start_session(agent=customization, **session_options)
            turn = None
            try:
                turn = await session.run(content, **turn_options)
                return turn
            finally:
                # Kept open when the run raised with an ``idempotency_key``: a retry with that key
                # continues the same session and turn, and ends it. ``Busy``: another run's session.
                retryable = turn is None and session_options.get("idempotency_key") is not None
                if not retryable and type(turn).__name__ != "Busy":
                    await _end_session(str(handle.name), session)

        return run_in_started_session
    results = _import_agents_sdk_module("mistralai.vibe_agents.sdk.transport.results")
    authoring = _import_agents_sdk_module("mistralai.vibe_agents.sdk.authoring.agent")
    run_one_turn = getattr(results, "run_one_turn", None)
    to_session_content = getattr(authoring, "_to_session_content", None)
    if run_one_turn is None or to_session_content is None:
        raise ImportError(_UPGRADE_HINT)

    async def run_in_created_session(customization: dict[str, Scalar], content: Any, options: dict[str, Any]) -> Any:
        if options:
            msg = f"{_UPGRADE_HINT}: this release can't pass {', '.join(sorted(options))} to a customized session"
            raise ImportError(msg)
        async with await handle.create_session(agent=customization) as session:
            return await run_one_turn(session, to_session_content(content))

    return run_in_created_session


def _import_agents_sdk() -> Any:
    return _import_agents_sdk_module("mistralai.agents").agents


def _import_agents_sdk_module(name: str) -> Any:
    try:
        return importlib.import_module(name)
    except ImportError as e:
        if e.name is not None and (e.name == "mistralai.agents" or "mistralai.agents".startswith(e.name)):
            raise ImportError(_INSTALL_HINT) from e
        msg = (
            f"The installed Agents SDK is not compatible with mistralai-evaluations (cannot import {name}: {e}): "
            f"upgrade it (`{_UPGRADE_COMMAND}`)"
        )
        raise ImportError(msg) from e


@dataclass(frozen=True)
class ControlPlane:
    """Where the managed agents of the evaluation's workspace live: the Agents API of its server.

    ``http_client`` is the evaluation client's, so the Agents API is reached as the same identity, and the
    same way (proxies, TLS) on mistralai 2. On mistralai 3, whose client runs on httpx2, the Agents SDK gets
    an httpx client with its request hooks, headers, timeout and TLS settings, and the proxy of the environment.

    When ``http_client`` authenticates its requests itself (a request hook that sets the ``Authorization``
    header: a service-account token, the identity of the user a workflow runs on behalf of), every Agents
    API call goes through it and ``api_key`` is never sent. Otherwise the calls carry ``api_key``.
    """

    url: str
    http_client: _http.AsyncClient | None = None
    api_key: str | None = None

    @property
    def authenticates_requests(self) -> bool:
        """Whether ``http_client`` sets the credentials of every request, rather than ``api_key``."""
        return _authenticates_requests(self.http_client)

    def key_for_direct_calls(self) -> str:
        """The API key, for Agents API calls that do not go through ``http_client`` (an Agents SDK older
        than 1.1.0rc14 can't send them through it).

        Refused when ``http_client`` authenticates its requests: the key would call the Agents API as
        the worker, not as the identity the evaluation runs as.
        """
        if self.api_key is None or self.authenticates_requests:
            raise ImportError(_CLIENT_UPGRADE_HINT)
        return self.api_key


def _load_deployed_agent(agents_sdk: Any, agent_name: str, control_plane: ControlPlane) -> Any:
    """The Agents SDK handle of a deployed agent on ``control_plane``.

    An Agents SDK whose ``load_from`` takes ``client=`` reads ``server_url=`` as the API root, with the
    control plane under ``/v2/agents``; an older one reads it as the control plane URL itself.
    """
    if "client" not in inspect.signature(agents_sdk.Agent.load_from).parameters:
        return agents_sdk.Agent.load_from(
            agent_name=agent_name, server_url=control_plane.url, api_key=control_plane.key_for_direct_calls()
        )
    server_url = control_plane.url.rstrip("/").removesuffix(AGENTS_API_PREFIX)
    if not control_plane.authenticates_requests:
        return agents_sdk.Agent.load_from(agent_name=agent_name, server_url=server_url, api_key=control_plane.api_key)
    # Imported here: it needs httpx, which comes with the Agents SDK.
    from mistralai.evaluations import _agents_transport

    # The session's requests go through the evaluation's client, whose hook replaces this placeholder.
    client = agents_sdk.Client(
        server_url=server_url,
        api_key=_SET_BY_REQUEST_HOOK,
        async_client=_agents_transport.agents_http_client(control_plane.http_client),
    )
    return agents_sdk.Agent.load_from(agent_name=agent_name, client=client)


async def _fetch_managed_agent(control_plane: ControlPlane, reference: str) -> dict[str, Any]:
    """The control plane record of a managed agent, by id or by name. Raises a readable error when it
    can't be found or reached."""
    async with _agents_client(control_plane) as client:
        try:
            agent_id = _as_uuid(reference)
            catalog_entry: dict[str, Any] = {}
            if agent_id is None:
                found = await client.get_agent_by_name(reference)
                agent_id = found.agent_id
                catalog_entry = {"agent_id": str(found.agent_id), "agent_name": found.agent_name}
            response = await client.make_request(HTTPMethod.GET, f"/agents/{agent_id}")
            if response.status_code == 404 and catalog_entry:
                # A built-in agent is in the catalog but has no record in the workspace: it runs, but its
                # settings are not exposed, so the spec records them as unknown.
                return catalog_entry
            response.raise_for_status()
        except _http.HTTP_STATUS_ERRORS as e:
            raise ValueError(_control_plane_error(control_plane, reference, e.response)) from e
        except _http.HTTP_ERRORS as e:
            msg = f"Could not reach the Agents API at {control_plane.url} to find agent {reference!r}: {e}"
            raise ValueError(msg) from e
    detail: dict[str, Any] = response.json()
    return detail


def _no_agents_api(response: _http.Response) -> bool:
    """A 404 from the gateway itself: this server does not serve the Agents API (e.g. a local stack
    without it), as opposed to an Agents API that has no such agent."""
    try:
        body = response.json()
    except ValueError:
        return False
    return isinstance(body, dict) and "no Route matched" in str(body.get("message", ""))


def _control_plane_error(control_plane: ControlPlane, reference: str, response: _http.Response) -> str:
    status = response.status_code
    if status == 404 and _no_agents_api(response):
        return f"This server has no Agents API ({control_plane.url}): agent {reference!r} can't be found there"
    if status == 404:
        return f"No deployed agent {reference!r} in this workspace ({control_plane.url})"
    if status in (401, 403):
        return f"The Agents API at {control_plane.url} rejected the credentials while looking up agent {reference!r}"
    return f"The Agents API at {control_plane.url} answered {status} while looking up agent {reference!r}"


async def _find_managed_agent(control_plane: ControlPlane, agent_name: str) -> dict[str, JsonValue] | None:
    """The deployed agent with this name, to link the run to it, or None when there is none.

    The link is what lets AI Studio open the agent from its runs, so the run does not start without
    an answer: a control plane that can't be reached, or that rejects the credentials, raises.
    """
    if agent_name == _SDK_DEFAULT_AGENT_NAME:
        return None
    if importlib.util.find_spec("mistralai.vibe_agents") is None:
        # The agent came from code without the Agents SDK client: nothing to link it with.
        logger.info("Run not linked to a deployed agent: the Agents SDK client is not installed")
        return None
    if importlib.util.find_spec("mistralai.vibe_agents.agents_client") is None:
        # An Agents SDK release without this client (mistralai-agents-sdk-alpha): the agent still runs.
        logger.warning(
            "Run not linked to a deployed agent: the installed Agents SDK has no Agents API client "
            f"(upgrade it with `{_UPGRADE_COMMAND}`)"
        )
        return None
    try:
        async with _agents_client(control_plane) as client:
            detail = await client.get_agent_by_name(agent_name)
    except _http.HTTP_STATUS_ERRORS as e:
        if e.response.status_code == 404 and _no_agents_api(e.response):
            # No managed agent can exist on this server, so there is no link to lose: the run goes on.
            logger.warning("Run not linked to a deployed agent: this server has no Agents API", url=control_plane.url)
            return None
        if e.response.status_code == 404:
            logger.debug("No deployed agent with this name to link the run to", agent_name=agent_name)
            return None
        raise ValueError(_control_plane_error(control_plane, agent_name, e.response)) from e
    except _http.HTTP_ERRORS as e:
        msg = f"Could not reach the Agents API at {control_plane.url} to find agent {agent_name!r}: {e}"
        raise ValueError(msg) from e
    # A link by name: the deployed agent may run other code than the evaluated one.
    return {"agent_id": str(detail.agent_id), "agent_name": detail.agent_name, "match": "name"}


@contextlib.asynccontextmanager
async def _agents_client(control_plane: ControlPlane) -> AsyncIterator[Any]:
    client_module = _import_agents_sdk_module("mistralai.vibe_agents.agents_client.client")
    # Imported here: it needs httpx, which comes with the Agents SDK.
    from mistralai.evaluations import _agents_transport

    agents_client = client_module.AgentsClient
    if control_plane.authenticates_requests:
        if "http_client" not in inspect.signature(agents_client).parameters:
            raise ImportError(_CLIENT_UPGRADE_HINT)
        # No key: the client's request hook sets the credentials. A borrowed client is left open.
        http_client = _agents_transport.agents_http_client(control_plane.http_client)
        async with agents_client(base_url=control_plane.url, http_client=http_client) as client:
            yield client
        return
    async with agents_client(
        base_url=control_plane.url,
        api_key=control_plane.key_for_direct_calls(),
        timeout_seconds=_CONTROL_PLANE_TIMEOUT_SECONDS,
        transport=_agents_transport.borrowed_transport(control_plane.http_client, control_plane.url),
    ) as client:
        yield client


def _as_uuid(value: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(value)
    except ValueError:
        return None
