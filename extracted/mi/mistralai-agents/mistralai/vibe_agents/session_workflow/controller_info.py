"""The response of the Agents API route ``GET /v2/agents/controller``."""

from enum import StrEnum

from pydantic import field_validator

from mistralai.vibe_agents._internal.wire_models import ForwardCompatibleModel


class ControllerFeature(StrEnum):
    """An Agents API change that an SDK feature needs during a Session, or a request shape the Agents API takes.

    An Agents API without the change drops or refuses what the feature sends, and no deploy-time
    check sees it.

    The Agents API lists a member only when its build has the code, and any flag or config that gates
    the code is on. Members are append-only: never rename or remove one. The enum starts empty,
    because an Agents API that serves this route has all the code main had when the route was added.
    """

    ENCRYPTED_SESSIONS = "encrypted_sessions"
    """Starts Sessions with ``content_encrypted`` set, and stores and relays their encrypted forms
    without reading them. An older Agents API refuses the start. Experimental."""
    OWN_SESSION_STEER_TURN = "own_session_steer_turn"
    """The Session control plane's ``steer_turn`` procedure, by which a Hook's context steers its own
    Turn."""
    WAKE_SESSION_EVENTS = "wake_session_events"
    """The Session control plane's ``wake_session_events`` procedure, by which a worker has the Agents
    API read the events of a Turn its Runtime started on its own, such as on a background process end."""
    PLATFORM_AGENT_SESSION_CONNECTORS = "platform_agent_session_connectors"
    """Starts a Session of a platform agent, such as ``vibe.code``, with ``connectors`` in its
    ``agent`` settings. An older Agents API refuses the start."""
    SESSION_INBOUNDS = "session_inbounds"
    """Serves ``put_session_inbounds``, the procedure a Session's Workflow puts its own inbounds with. An older
    Agents API does not know the procedure. Experimental."""
    NON_DEFAULT_AGENTS = "non_default_agents"
    """Publishes a version that the agent name does not resolve to (``default: false`` on ``/agents/register`` and
    ``/agents``), and starts a Session on a version by its ID (``agent_id`` on ``POST /sessions``). Both fields are
    must-understand; an Agents API that predates must-understand drops them, so it publishes the version as the
    default, and starts the application's default agent for a start with no ``agent_name``."""
    PLATFORM_AGENT_SESSION_SKILLS = "platform_agent_session_skills"
    """Starts a Session of a platform agent, such as ``vibe.code``, with ``skills`` in its ``agent`` settings. An
    older Agents API refuses the start. It says nothing of the platform agents' workers: a client sends ``skills``
    once they are deployed."""
    AGENT_CONFIG_VERSION_2 = "agent_config_version_2"
    """``/agents`` and ``/agents/register`` take an agent's settings in configuration version 2 (``AgentSettings``) and
    store every setting that the SDK sends, except ``skills``: an agent with skills registers in version 1. ``agents
    deploy`` and ``agents serve`` send version 2 to an Agents API that lists it, and version 1 otherwise. An
    Agents API can have the version 2 edge without this member: it then refuses some settings in version 2 that
    it stores in version 1, such as a sandbox's network. The version 2 edge checks a body with the limits of the
    ``AgentSettings`` it was built with, where version 1 stores a value that only a current limit refuses: an SDK
    that lifts such a limit needs a newer member, which it sends version 2 to."""
    AGENT_SETTINGS_SKILLS = "agent_settings_skills"
    """``/agents`` and ``/agents/register`` also store the ``skills`` of configuration version 2, as references.
    ``agents deploy`` and ``agents serve`` send an agent's settings with skills only to an Agents API that lists it,
    and version 1 otherwise."""
    CALLBACK_ROUTES = "callback_routes"
    """Serves ``put_callback_route`` and ``close_callback_route``, and routes a click on a card that a route holds to
    its Session with the ``deliver_callback_event`` Update. An older controller routes no click, even one that serves
    the procedures. Listed whatever a workspace's channels flag says: a put can still be refused for one workspace.
    Experimental."""


class ControllerInfo(ForwardCompatibleModel):
    """The Agents API's build and the features it supports."""

    version: str
    """The Agents API's ``SERVICE_VERSION``, the deployed image tag. It is for people to read. Gate on
    ``features``, never on ``version``."""
    features: list[ControllerFeature]
    """The features this Agents API supports. Validation drops names this SDK does not know. A
    non-string entry still fails validation."""

    @field_validator("features", mode="before")
    @classmethod
    def _drop_unknown_features(cls, value: object) -> object:
        # A newer Agents API can list features added after this SDK version. Non-strings stay, so
        # validation rejects them.
        if not isinstance(value, list):
            return value
        known = {feature.value for feature in ControllerFeature}
        return [name for name in value if not isinstance(name, str) or name in known]


__all__ = ["ControllerFeature", "ControllerInfo"]
