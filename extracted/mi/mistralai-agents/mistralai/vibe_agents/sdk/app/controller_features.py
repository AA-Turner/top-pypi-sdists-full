"""The controller features an agent needs during a Session, checked when `agents deploy` or `agents serve` registers it.

An older controller drops or refuses what such a feature sends during a Session, so the agent would fail
mid-Session. Checking at registration makes it fail there instead. Agent config needs no entry here: the
control plane refuses a ``MustUnderstand()`` field it does not know.
"""

import asyncio
import contextlib
import logging
import random
from collections.abc import Awaitable, Callable, Mapping
from types import MappingProxyType

import httpx

from mistralai.vibe_agents.agents_client import AgentsClient
from mistralai.vibe_agents.sdk.app.loader import AgentApp
from mistralai.vibe_agents.session_workflow.agent_settings import AgentSettings
from mistralai.vibe_agents.session_workflow.controller_info import ControllerFeature, ControllerInfo

_logger = logging.getLogger(__name__)

# The waits before each new read of a rate-limited `GET /controller`, for an agent that cannot fall back to version 1.
_RATE_LIMIT_DELAYS_SECONDS = (1.0, 2.0, 4.0)
_MAX_RETRY_AFTER_SECONDS = 30.0


class ControllerFeaturesUnreadableError(Exception):
    """The controller's features could not be read, and the agent cannot register without them."""


# For each ControllerFeature member, what in an agent needs it, such as "subagent 'research'", or None when
# nothing does. A member added to the enum gets its entry here.
FEATURE_NEEDS: Mapping[ControllerFeature, Callable[[AgentApp], str | None]] = {
    # The worker change that enables encryption adds a MustUnderstand registration field, which is its own check.
    ControllerFeature.ENCRYPTED_SESSIONS: lambda _app: None,
    # Only the experimental ``hook_session_client(ctx).send_message`` needs it, and fails naming it.
    ControllerFeature.OWN_SESSION_STEER_TURN: lambda _app: None,
    # Without it the worker logs a warning, and a turn a process end starts shows at the next input.
    ControllerFeature.WAKE_SESSION_EVENTS: lambda _app: None,
    # A Session's connectors come from the client that starts it, not from the agent's code: the platform's own client
    # checks the member before it sends them, and an older controller refuses them on any other agent.
    ControllerFeature.PLATFORM_AGENT_SESSION_CONNECTORS: lambda _app: None,
    # A worker can't tell statically whether a tool puts inbounds: an older controller's uncoded 404 is the gate.
    ControllerFeature.SESSION_INBOUNDS: lambda _app: None,
    # Nothing in an agent needs it: `--no-default` and a client start by agent ID each check it themselves.
    ControllerFeature.NON_DEFAULT_AGENTS: lambda _app: None,
    # As for connectors: only a platform agent takes a Session's skills, and its own client checks the member first.
    ControllerFeature.PLATFORM_AGENT_SESSION_SKILLS: lambda _app: None,
    # Nothing in an agent needs it: it picks the configuration version that a deploy or a registration sends.
    ControllerFeature.AGENT_CONFIG_VERSION_2: lambda _app: None,
    # As above: it picks the configuration version for an agent whose settings have skills.
    ControllerFeature.AGENT_SETTINGS_SKILLS: lambda _app: None,
    # No outbound runs yet (`_OUTBOUNDS_RUN`), so no agent posts a card that needs it.
    ControllerFeature.CALLBACK_ROUTES: lambda _app: None,
}

NO_DEFAULT_OPTION = "--no-default"
# Inbounds belong to the agent name, which resolves to the default: a non-default version holds none.
NO_DEFAULT_INBOUNDS_REFUSAL = (
    f"This agent declares inbounds (channels=), which reach the version its name resolves to: drop "
    f"{NO_DEFAULT_OPTION}, or remove the inbounds."
)


def required_controller_features(app: AgentApp, *, non_default: bool = False) -> Mapping[ControllerFeature, str]:
    """Each feature ``app`` needs, with what in ``app`` needs it; ``non_default`` adds what ``--no-default`` needs."""
    required: dict[ControllerFeature, str] = {}
    if non_default:
        required[ControllerFeature.NON_DEFAULT_AGENTS] = NO_DEFAULT_OPTION
    for feature, needs in FEATURE_NEEDS.items():
        reason = needs(app)
        if reason is not None:
            required[feature] = reason
    return MappingProxyType(required)


async def read_controller_info(
    client: AgentsClient, required: Mapping[ControllerFeature, str], *, may_fall_back: bool = True
) -> ControllerInfo | None:
    """The features of the controller ``client`` reaches, or None for one older than ``GET /controller`` (a 404).

    Without a required feature, the answer only picks the configuration version, so a read that the network or the
    server fails, a 429, or an answer that is not the route's, gives None and the request is sent in version 1, as
    before the route was read. Another refusal, such as a 401 for a bad key, raises: the request would get it too.
    With a required feature, every failure raises as every other Agents API call does: the refusal needs the answer.

    When ``may_fall_back`` is false, for an agent that version 1 stores with fewer settings (see
    `version_1_stores_less`), a 429 is read again a few times, and a failure that would give None raises
    `ControllerFeaturesUnreadableError` instead.
    """
    for delay in (*_RATE_LIMIT_DELAYS_SECONDS, None):
        try:
            return await client.get_controller_info()
        # ValueError: a body that is not JSON, or not the route's model.
        except (httpx.HTTPError, ValueError) as error:
            status = error.response.status_code if isinstance(error, httpx.HTTPStatusError) else None
            rate_limited = status == httpx.codes.TOO_MANY_REQUESTS
            if isinstance(error, httpx.HTTPStatusError) and rate_limited and not may_fall_back and delay is not None:
                await _sleep(_retry_after(error.response) or delay + random.uniform(0, delay / 4))  # noqa: S311
                continue
            # A rate limit is as passing as a 5xx: many workers that start at once must not fail on it.
            refused = status is not None and status < 500 and not rate_limited
            if required or refused:
                raise
            if not may_fall_back:
                raise ControllerFeaturesUnreadableError(
                    f"Could not read the Agents API's features ({_describe(error)}). This agent needs them to "
                    "register: the previous configuration shape would store it without some of its settings, such "
                    "as its Registry skills, as a new agent. Try again."
                ) from error
            _logger.warning(
                "Could not read the Agents API's features (%s); sending the agent's configuration in version 1",
                error,
            )
            return None
    raise AssertionError("unreachable: the last read raises or returns")


async def _sleep(seconds: float) -> None:
    await asyncio.sleep(seconds)


def _retry_after(response: httpx.Response) -> float | None:
    with contextlib.suppress(KeyError, ValueError):
        return min(float(response.headers["Retry-After"]), _MAX_RETRY_AFTER_SECONDS)
    return None


def _describe(error: Exception) -> str:
    if isinstance(error, httpx.HTTPStatusError):
        return f"HTTP {error.response.status_code}"
    return str(error) or type(error).__name__


def controller_feature_refusal(info: ControllerInfo | None, required: Mapping[ControllerFeature, str]) -> str | None:
    """Why the controller that ``info`` describes cannot run an agent that needs ``required``, or None when it can.

    ``info`` is None for a controller older than ``GET /controller``, which supports no feature.
    """
    supported: set[ControllerFeature] = set()
    if info is not None:
        supported = set(info.features)
    missing = sorted(feature for feature in required if feature not in supported)
    if not missing:
        return None
    if info is None:
        controller = "The Agents API predates GET /v2/agents/controller, so it"
    else:
        controller = f"The Agents API (version {info.version})"
    needs = ", ".join(f"{feature} (needed by {required[feature]})" for feature in missing)
    # Two features can have the same cause: name it once.
    reasons = " and ".join(dict.fromkeys(required[feature] for feature in missing))
    return f"{controller} does not support {needs}. Upgrade the Agents API, or remove {reasons}."


def takes_agent_settings(info: ControllerInfo | None, settings: AgentSettings | None) -> bool:
    """Whether the controller stores every setting of ``settings`` in a configuration version 2 body."""
    if info is None or settings is None or ControllerFeature.AGENT_CONFIG_VERSION_2 not in info.features:
        return False
    return not settings.skills or ControllerFeature.AGENT_SETTINGS_SKILLS in info.features


def version_1_stores_less(settings: AgentSettings | None) -> bool:
    """Whether the version 1 body of an agent with ``settings`` stores fewer of its settings than version 2.

    The control plane keeps one snapshot for each stored configuration, so such an agent would get a new agent each
    time a failed controller read sent it in version 1 instead of version 2, and back. Version 1 has no place for the
    skills of the settings.
    """
    return settings is not None and bool(settings.skills)


# What a controller of a release before `agent_settings_skills` answers, with a 400, to version 2 skills.
_SKILLS_NOT_STORED = "The control plane cannot store these agent settings of configuration version 2 yet: skills"


async def send_in_version_2_or_1[T](
    send: Callable[[AgentSettings | None], Awaitable[T]], settings: AgentSettings | None
) -> T:
    """``send(settings)``, sent again in version 1 when the controller cannot store one of ``settings`` yet.

    The pod that answered ``GET /controller`` may be of a newer build than the pod that gets the request, during a
    rolling deploy, a rollback or an upgrade. A build before ``agent_settings_skills`` answers 400 to skills, and stores
    none in version 1 either. Only that refusal is sent again: another setting refused this way may have a more open
    shape in version 1.
    """
    try:
        return await send(settings)
    except httpx.HTTPStatusError as error:
        if settings is None or not _refuses_only_skills(error.response):
            raise
        _logger.warning(
            "The Agents API could not store the agent's configuration in version 2 (%s); sending it in version 1",
            error.response.text,
        )
        return await send(None)


def _refuses_only_skills(response: httpx.Response) -> bool:
    if response.status_code != httpx.codes.BAD_REQUEST:
        return False
    with contextlib.suppress(ValueError, KeyError, TypeError):
        return bool(response.json()["detail"] == _SKILLS_NOT_STORED)
    return False


__all__ = [
    "ControllerFeaturesUnreadableError",
    "FEATURE_NEEDS",
    "NO_DEFAULT_INBOUNDS_REFUSAL",
    "NO_DEFAULT_OPTION",
    "controller_feature_refusal",
    "read_controller_info",
    "required_controller_features",
    "send_in_version_2_or_1",
    "takes_agent_settings",
    "version_1_stores_less",
]
