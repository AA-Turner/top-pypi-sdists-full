"""A delivered task's agno model client on the xpander LLM gateway, when the controller stamped a route on it.

Mirror of xpander-mono `xpander_dev_utils/llm_gateway/agno_route.py` and the agent-worker's
`utils/llm_gateway_route.py` (the SDK cannot import either). The controller hands a listener that sends
`supports_llm_gateway=true` the gateway's address and a run token for one delivery
(`payload_extension["llm_gateway"]`, never written back); the run's model is pointed at the gateway when its
provider has a gateway wire, and keeps its direct path otherwise. Keep the rules identical on both sides.
"""

import asyncio
from copy import copy
from typing import (
    Any,
    Awaitable,
    Callable,
    Dict,
    Iterable,
    List,
    Mapping,
    NamedTuple,
    Optional,
    Tuple,
)

from loguru import logger

from xpander_sdk.models.generic import LLMCredentials

RUN_ROUTE_FIELD = "llm_gateway"
ROUTE_BASE_URL = "base_url"
ROUTE_TOKEN = "token"
GATEWAY_KEY_HEADER = "x-xpander-api-key"

WIRE_ANTHROPIC = "anthropic"
WIRE_OPENAI = "openai"
OPENAI_PATH = "/v1"
MODEL_PIN_SEPARATOR = "::"
BEDROCK_MARKER = "anthropic."
OPENAI_FINE_TUNE_PREFIX = "ft:"

REASON_CUSTOM_ENDPOINT = "custom_endpoint"
REASON_OIDC = "oidc_llm_token"
REASON_OWN_CREDENTIAL = "own_credential"
REASON_CUSTOM_PROVIDER = "custom_provider"
REASON_MODEL_OVERRIDE = "model_override"
# a turn picked on an org custom provider is served by the controller's proxy, never the gateway
CUSTOM_PROVIDER_EXTENSION_FIELD = "llm_custom_provider"
# the task fields point_agent_at_gateway may re-spell for the wire; restored once the model is built
TASK_MODEL_FIELDS = ("llm_model_provider", "llm_model_name")

_CREDENTIAL_NAME = "xpander-llm-gateway"
_MODERATION_GUARDRAIL = "OpenAIModerationGuardrail"
_STRICT_ENDPOINT_FIT = "XpanderToolFieldStripping"


class GatewayRoute(NamedTuple):
    base_url: str
    token: str


class Wire(NamedTuple):
    provider: str
    model: str
    base_url: str
    from_bedrock: bool = False


class RoutedRun(NamedTuple):
    wire: Wire
    provider: str
    model: str
    moderation_key: Optional[str]


def route_of(extension: Any) -> Optional[GatewayRoute]:
    """The gateway route a delivery carries, or None."""
    stamp = extension.get(RUN_ROUTE_FIELD) if isinstance(extension, Mapping) else None
    if not isinstance(stamp, Mapping):
        return None
    base = str(stamp.get(ROUTE_BASE_URL) or "").strip().rstrip("/")
    token = str(stamp.get(ROUTE_TOKEN) or "").strip()
    return GatewayRoute(base, token) if base and token else None


def without_route(extension: Any) -> Any:
    """The extension minus the delivery stamp; anything else comes back as it was."""
    if isinstance(extension, Mapping) and RUN_ROUTE_FIELD in extension:
        return {k: v for k, v in extension.items() if k != RUN_ROUTE_FIELD}
    return extension


def take_route(task: Any) -> Optional[GatewayRoute]:
    """This delivery's route, taken off the task so it is never written back, and kept on the task for its model build."""
    extension = getattr(task, "payload_extension", None)
    route = route_of(extension)
    stripped = without_route(extension)
    if stripped is not extension:
        task.payload_extension = stripped
    try:
        # on the task itself, so two deliveries never share or clear each other's route
        task._llm_gateway_route = route
    except (AttributeError, ValueError):
        logger.warning(
            "gateway route not kept: the task object takes no private attributes"
        )
        return None
    return route


# a hung controller costs a run this much before it starts on its direct path
PARKED_ROUTE_TIMEOUT_SECONDS = 5.0


async def take_parked_route(
    task: Any, configuration: Any, agent_id: str
) -> Optional[GatewayRoute]:
    """A run posted straight to this container's /invoke never passed the listener: the route the controller parked for it, taken once."""
    # a route only ever comes from the controller: one in the posted body is dropped
    task.payload_extension = without_route(getattr(task, "payload_extension", None))
    parked = None
    if str(getattr(task, "agent_id", "") or "") != str(agent_id):
        # only this container's own agent's runs: another agent's route is never asked for
        logger.warning(
            f"event=sdk.llm_route.parked_skipped task_id={task.id} reason=agent_mismatch"
        )
    else:
        parked = await _ask_parked_route(task, configuration, agent_id)
    route = route_of({RUN_ROUTE_FIELD: parked})
    try:
        task._llm_gateway_route = route
    except (AttributeError, ValueError):
        return None
    return route


async def _ask_parked_route(task: Any, configuration: Any, agent_id: str) -> Any:
    import httpx

    from xpander_sdk.consts.api_routes import APIRoute
    from xpander_sdk.core.xpander_api_client import APIClient

    try:
        return await asyncio.wait_for(
            APIClient(configuration=configuration).make_request(
                path=APIRoute.TakeLLMGatewayRoute.value.format(
                    agent_id=agent_id, task_id=task.id
                ),
                method="POST",
            ),
            timeout=PARKED_ROUTE_TIMEOUT_SECONDS,
        )
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            # nothing parked (switch off, or not a gateway run): the run keeps its direct path
            logger.debug(f"no parked gateway route for task {task.id}")
        else:
            logger.warning(
                f"event=sdk.llm_route.parked_unread task_id={task.id} "
                f"status={e.response.status_code}"
            )
    except Exception as e:
        logger.warning(
            f"event=sdk.llm_route.parked_unread task_id={task.id} "
            f"error={type(e).__name__}"
        )
    return None


def route_for(task: Any) -> Optional[GatewayRoute]:
    route = getattr(task, "_llm_gateway_route", None)
    return route if isinstance(route, GatewayRoute) else None


def is_bedrock_anthropic(model: Optional[str]) -> bool:
    return BEDROCK_MARKER in (model or "").strip().lower()


def openai_model(model: str) -> str:
    if model.strip().lower().startswith(OPENAI_FINE_TUNE_PREFIX):
        return f"openai{MODEL_PIN_SEPARATOR}{model}"
    return model


def wire_for(
    provider: Optional[str], model: Optional[str], base_url: str
) -> Optional[Wire]:
    """The gateway wire for a run's provider and model, or None when the run keeps its direct path."""
    provider = (provider or "").strip().lower()
    model = (model or "").strip()
    root = base_url.rstrip("/")
    if not model:
        return None
    if provider == "anthropic":
        return Wire(WIRE_ANTHROPIC, model, root)
    if provider == "amazon_bedrock" and is_bedrock_anthropic(model):
        return Wire(WIRE_ANTHROPIC, model, root, from_bedrock=True)
    if provider == "openai":
        return Wire(WIRE_OPENAI, openai_model(model), f"{root}{OPENAI_PATH}")
    return None


def stays_direct(provider: Optional[str]) -> str:
    return f"leg:{(provider or '-').strip().lower() or '-'}"


def _value(field: Any) -> str:
    return str(getattr(field, "value", field) or "").strip()


def _credential_value(agent: Any) -> Optional[str]:
    credentials = getattr(agent, "llm_credentials", None)
    return (
        credentials.get("value")
        if isinstance(credentials, dict)
        else getattr(credentials, "value", None)
    ) or None


def _original_openai_key(agent: Any) -> Optional[str]:
    """The key the SDK would have handed the OpenAI moderation guardrail; the run token is not an OpenAI key."""
    from os import getenv

    own = _credential_value(agent)
    env = getenv("AGENTS_OPENAI_API_KEY") or getenv("OPENAI_API_KEY")
    if getenv("IS_XPANDER_CLOUD", "false") == "true":
        return own or env
    return env or own


def point_agent_at_gateway(
    agent: Any, task: Any, route: GatewayRoute
) -> Tuple[Optional[RoutedRun], Optional[str]]:
    """(the routed run, None) after re-pointing the agent's model settings at the gateway, else (None, why it stays direct)."""
    if _value(getattr(agent, "llm_api_base", None)):
        return None, REASON_CUSTOM_ENDPOINT
    if getattr(agent, "use_oidc_pre_auth_token_for_llm", False):
        return None, REASON_OIDC
    if _credential_value(agent):
        return None, REASON_OWN_CREDENTIAL
    extension = getattr(task, "payload_extension", None)
    if isinstance(extension, Mapping) and extension.get(
        CUSTOM_PROVIDER_EXTENSION_FIELD
    ):
        return None, REASON_CUSTOM_PROVIDER
    on_task = bool(_value(getattr(task, "llm_model_provider", None)))
    provider = _value(
        getattr(task, "llm_model_provider", None)
        if on_task
        else getattr(agent, "model_provider", None)
    ).lower()
    model = _value(
        getattr(task, "llm_model_name", None) or getattr(agent, "model_name", None)
    )
    wire = wire_for(provider, model, route.base_url)
    if wire is None:
        return None, stays_direct(provider)
    moderation_key = _original_openai_key(agent) if provider == "openai" else None
    _trust_gateway(route.base_url)
    agent.llm_api_base = wire.base_url
    # the run token stands in for the provider key: in cloud the SDK prefers the agent's own credential
    agent.llm_credentials = LLMCredentials(name=_CREDENTIAL_NAME, value=route.token)
    headers = dict(getattr(agent, "llm_extra_headers", None) or {})
    # read by the gateway before any provider key header, so a key in the env never stands in for the run
    headers[GATEWAY_KEY_HEADER] = route.token
    agent.llm_extra_headers = headers
    if wire.provider != provider:
        if on_task:
            task.llm_model_provider = wire.provider
        else:
            agent.model_provider = wire.provider
    if wire.model != model:
        # whichever field the build reads the model from: a task override wins over the agent's own
        if getattr(task, "llm_model_name", None):
            task.llm_model_name = wire.model
        else:
            agent.model_name = wire.model
    return RoutedRun(wire, provider, model, moderation_key), None


def _trust_gateway(base_url: str) -> None:
    """The gateway the controller routed this run to is a platform endpoint; the endpoint address check leaves it alone."""
    try:
        from xpander_sdk.modules.backend.frameworks.agno import trust_llm_endpoint

        trust_llm_endpoint(base_url)
    except Exception as e:
        # the run still calls the gateway; the endpoint address check may then refuse it, and this says why
        logger.warning(f"gateway endpoint not marked trusted: {type(e).__name__}: {e}")


def _sub_teams(agno_args: Dict[str, Any]) -> List[Any]:
    """Every team below the leader, depth first."""
    teams: List[Any] = []
    pending = [
        m for m in (agno_args.get("members") or []) if getattr(m, "members", None)
    ]
    while pending:
        team = pending.pop()
        teams.append(team)
        pending.extend(m for m in team.members if getattr(m, "members", None))
    return teams


async def route_nested_teams(
    agno_args: Dict[str, Any],
    task: Any,
    route: GatewayRoute,
    load_agent: Callable[[str], Awaitable[Any]],
    build_model: Callable[[Any, Any], Awaitable[Any]],
) -> List[RoutedRun]:
    """A sub-team's own members run its leader's model, which the build made direct: rebuilt on the gateway by the same rules."""

    async def _prepare(team: Any) -> Tuple[Any, Optional[RoutedRun], Any]:
        agent_id = str(getattr(team, "id", "") or "")
        step = "load"
        try:
            # copies: the loaded agent may be a cached one, and the task keeps the run's own override
            agent = copy(await load_agent(agent_id))
            view = copy(task)
            routed, reason = point_agent_at_gateway(agent, view, route)
            if routed is None:
                logger.info(
                    f"event=sdk.llm_route scope=team_member agent_id={agent_id} "
                    f"llm_route=direct reason={reason or '-'}"
                )
                return team, None, None
            step = "build"
            return team, routed, await build_model(agent, view)
        except Exception as e:
            logger.warning(
                f"event=sdk.llm_route.member_failed agent_id={agent_id} step={step} "
                f"error={type(e).__name__}"
            )
            raise

    # a routed run never leaves a member on a direct client: a sub-team that cannot be prepared fails the run
    prepared = await asyncio.gather(*(_prepare(team) for team in _sub_teams(agno_args)))
    routed_runs: List[RoutedRun] = []
    for team, routed, model in prepared:
        if routed is None:
            continue
        fit_model(model, routed)
        for member in team.members:
            member.model = model
        routed_runs.append(routed)
        logger.info(
            f"event=sdk.llm_route scope=team_member agent_id={getattr(team, 'id', None)} "
            f"llm_route=gateway_direct provider={routed.provider} "
            f"wire={routed.wire.provider} model={routed.wire.model}"
        )
    return routed_runs


def _optimizers(agno_args: Dict[str, Any]) -> Iterable[Tuple[Any, Any]]:
    leader_model = agno_args.get("model")
    optimizer = agno_args.get("compression_manager")
    if optimizer is not None:
        yield optimizer, leader_model
    pending = list(agno_args.get("members") or [])
    while pending:
        member = pending.pop()
        member_optimizer = getattr(member, "compression_manager", None)
        if member_optimizer is not None:
            yield member_optimizer, getattr(member, "model", None) or leader_model
        pending.extend(getattr(member, "members", None) or [])


def fit_built_args(agno_args: Dict[str, Any], task: Any, routed: RoutedRun) -> None:
    """Fit what the SDK built around the gateway client: compaction, fallback, Bedrock's own request rules, moderation."""
    for optimizer, run_model in _optimizers(agno_args):
        # the dedicated compaction client calls a provider on a platform key; on the gateway it compacts on the run's own model
        if hasattr(optimizer, "compaction_model"):
            optimizer.compaction_model = None
        if run_model is not None and hasattr(optimizer, "model"):
            optimizer.model = run_model
    drop_fallback_chain(agno_args)
    fit_model(agno_args.get("model"), routed)
    if (routed.wire.provider, routed.wire.model) != (routed.provider, routed.model):
        _restamp_capabilities(task, routed.provider, routed.model)
    if routed.provider == "openai":
        for hook in agno_args.get("pre_hooks") or []:
            if type(hook).__name__ == _MODERATION_GUARDRAIL and hasattr(
                hook, "api_key"
            ):
                hook.api_key = routed.moderation_key


def drop_fallback_chain(agno_args: Dict[str, Any]) -> None:
    """No vendor-host fallback on a gateway run: its legs would skip the gateway's redaction, key policy and billing, and the gateway runs the org's own chain."""
    if "fallback_models" in agno_args:
        agno_args["fallback_models"] = []
    model = agno_args.get("model")
    # a disarmed model raises the provider's own error instead of the one that asks for a chain
    if getattr(model, "_xp_chain_active", False):
        model._xp_chain_active = False


def fit_model(model: Any, routed: RoutedRun) -> None:
    """The request rules the model and the provider's own client have: no temperature where Claude rejects one, OpenAI's raw client."""
    if model is None:
        return
    # Claude 4.7 and later (Fable, Mythos) answer a sampling temperature with a 400 on every wire, whatever was set
    from xpander_sdk.modules.backend.frameworks.agno import claude_rejects_temperature

    if claude_rejects_temperature(routed.model) or claude_rejects_temperature(routed.wire.model):
        model.temperature = None
    if routed.provider == "openai" and type(model).__name__ == _STRICT_ENDPOINT_FIT:
        model.__class__ = type(model).__mro__[1]


def _restamp_capabilities(task: Any, provider: str, model: str) -> None:
    """Attachments are planned against the catalog entry of the provider and model the call is served on."""
    try:
        from xpander_sdk.media.caps import resolve_task_capabilities

        extension = getattr(task, "payload_extension", None)
        media_caps = (
            extension.get("media_caps") if isinstance(extension, dict) else None
        )
        task._model_capabilities = resolve_task_capabilities(
            provider, model.lower(), media_caps
        )
    except Exception as e:
        logger.warning(
            f"model capabilities not re-stamped for the gateway run: {type(e).__name__}"
        )


def log_route(
    task_id: Any, agent_id: Any, routed: Optional[RoutedRun], reason: Optional[str]
) -> None:
    if routed is not None:
        logger.info(
            f"event=sdk.llm_route task_id={task_id} agent_id={agent_id} llm_route=gateway_direct "
            f"provider={routed.provider} wire={routed.wire.provider} model={routed.wire.model}"
        )
    else:
        logger.info(
            f"event=sdk.llm_route task_id={task_id} agent_id={agent_id} llm_route=direct reason={reason or '-'}"
        )
