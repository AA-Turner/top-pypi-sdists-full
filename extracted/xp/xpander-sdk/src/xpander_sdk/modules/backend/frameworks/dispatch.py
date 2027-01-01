from typing import Any, Callable, Dict, List, Optional

from xpander_sdk.models.frameworks import (
    Framework,
    should_include_description_in_prompt,
    stored_framework,
)
from xpander_sdk.modules.agents.sub_modules.agent import Agent
from xpander_sdk.modules.tasks.sub_modules.task import Task

HIDDEN_MCP_TOOLKITS_ARG = "_xpander_hidden_mcp_toolkits"


class AgentArgs(dict):
    """Framework agent kwargs; the SDK-owned MCP toolkits the caller must close ride as an attribute, not a key."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._hidden_mcp_toolkits = list(super().pop(HIDDEN_MCP_TOOLKITS_ARG, None) or [])
        self._toolkits_read = False
        self._toolkits_popped = False

    @property
    def hidden_mcp_toolkits(self) -> List[Any]:
        # a caller that also pops the old key gets each toolkit once, whichever path it reads first
        if self._toolkits_popped:
            return []
        self._toolkits_read = True
        return self._hidden_mcp_toolkits

    @hidden_mcp_toolkits.setter
    def hidden_mcp_toolkits(self, value: List[Any]) -> None:
        self._hidden_mcp_toolkits = list(value or [])

    def pop(self, key: Any, *default: Any) -> Any:
        # callers written for the old key (deployed workers, harness) still get the toolkits to close
        if key == HIDDEN_MCP_TOOLKITS_ARG and key not in self:
            if self._toolkits_read:
                return []
            self._toolkits_popped = True
            return self._hidden_mcp_toolkits
        return super().pop(key, *default)


def _member_loader(team_agents: Dict[str, Any]) -> Callable[[str], Any]:
    """The sub-team leaders the team build already loaded, by id."""

    async def _load(agent_id: str) -> Any:
        return team_agents[agent_id]

    return _load


async def _member_model(agent: Agent, task: Optional[Task]) -> Any:
    """A sub-team leader's model, built by the agno builder from its re-pointed settings."""
    from .agno import _aget_org_default_llm_headers, _load_llm_model

    headers = await _aget_org_default_llm_headers(agent)
    return _load_llm_model(agent=agent, task=task, org_default_llm_headers=headers)


async def dispatch_get_args(
    agent: Agent,
    task: Optional[Task] = None,
    override: Optional[Dict[str, Any]] = None,
    tools: Optional[List[Callable]] = None,
    is_async: Optional[bool] = True,
    auth_events_callback: Optional[Callable] = None,
) -> AgentArgs:
    """
    Dispatch to the correct framework-specific argument resolver.

    Args:
        agent (Agent): The agent to generate args for.
        task (Optional[Task]): Optional runtime task.
        override (Optional[Dict[str, Any]]): Dict of override values.
        tools (Optional[List[Callable]]): Optional additional tools to be added to the agent arguments.
        is_async (Optional[bool]): Is in Async Context?.
        auth_events_callback (Optional[Callable]): Optional callback function (async or sync) that receives (agent, task, event) for authentication events only.

    Returns:
        AgentArgs: Arguments for instantiating the framework agent.
    """
    # keep the stored framework before the rewrite below, so a reused agent keeps its rule
    if stored_framework(agent) is None:
        try:
            agent._stored_framework = agent.framework
        except (AttributeError, TypeError):
            pass  # an agent constructed without its private state
    include_description = should_include_description_in_prompt(agent)
    agent.framework = Framework.Agno
    match agent.framework:
        case Framework.Agno:
            from .agno import TEAM_AGENTS_ARG, build_agent_args
            from .gateway_route import (
                REASON_MODEL_OVERRIDE,
                TASK_MODEL_FIELDS,
                fit_built_args,
                log_route,
                point_agent_at_gateway,
                route_for,
                route_nested_teams,
            )

            route = route_for(task) if task is not None else None
            routed = None
            task_fields = None
            if route is not None and (override or {}).get("model") is not None:
                # the caller built its own model; it keeps that model's endpoint
                log_route(
                    getattr(task, "id", None),
                    getattr(agent, "id", None),
                    None,
                    REASON_MODEL_OVERRIDE,
                )
            elif route is not None:
                # a shallow copy (re-pointing replaces fields, never mutates one), so a cached agent another task
                # builds from at the same time never sees this run's token
                agent = agent.model_copy()
                task_fields = {
                    name: getattr(task, name, None) for name in TASK_MODEL_FIELDS
                }
                routed, reason = point_agent_at_gateway(agent, task, route)
                log_route(
                    getattr(task, "id", None),
                    getattr(agent, "id", None),
                    routed,
                    reason,
                )
            try:
                args = await build_agent_args(
                    xpander_agent=agent,
                    task=task,
                    override=override,
                    tools=tools,
                    is_async=is_async,
                    auth_events_callback=auth_events_callback,
                    include_description=include_description,
                )
            finally:
                if task_fields is not None:
                    # the task keeps its own override once the model is built; only the client knew the wire
                    for name, value in task_fields.items():
                        setattr(task, name, value)
            # always off the args: an agno Team rejects it
            team_agents = args.pop(TEAM_AGENTS_ARG, None) or {}
            if routed is not None:
                await route_nested_teams(
                    args, task, route, _member_loader(team_agents), _member_model
                )
                fit_built_args(args, task, routed)
            # Agent(**args) rejects the private key, so it never reaches the caller as one
            return AgentArgs(args)
        # case Framework.Langchain: # PLACEHOLDER
        #     from .langchain import build_agent_args
        #     return await build_agent_args(xpander_agent=agent, task=task, override=override)
        case _:
            raise NotImplementedError(
                f"Framework '{agent.framework.value}' is not supported."
            )
