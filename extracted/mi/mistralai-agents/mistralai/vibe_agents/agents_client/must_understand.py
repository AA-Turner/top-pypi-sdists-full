"""Settings a control plane must apply: it refuses the request when it does not know them.

This SDK can be newer than the control plane it talks to. Every agent request sends the
``X-Mistral-Must-Understand`` header, which asks the control plane to drop the content it does not know
instead of refusing the request, and lists the settings it must not drop: the ones that restrict what the
agent can do, or that the control plane acts on. A control plane that does not know one of those refuses
the request with a ``must_understand`` error. Without the header, a control plane stays strict. Every Session
call sends the header too: the start lists its marked fields, and the protocol calls send it empty, since their
bodies carry no ``MustUnderstand`` field; the control plane itself refuses to drop the field a call exists for,
such as the message.

The control plane drops what it does not know, for values exactly as for fields: an unknown value removes
its field, or the object that holds it, and is never replaced by another value. Only this SDK knows what a
new field or a new value means, so it decides what must not be lost:

- A setting that the control plane acts on, or that restricts the agent, is marked with
  ``MustUnderstand()`` on its field, in particular when its default is more open than what the user asked
  for. A marked field is listed only when the request sends it with a value that is not its default and not
  empty, so an agent that does not use the setting still reaches a control plane that predates it: the
  default must therefore be what a control plane that does not know the field already does.
- A setting that the worker applies from the agent's code is safe to drop: losing it changes only the copy
  the control plane stores. The field classification test lists these settings.
- An agent without code is marked the same way, for its settings that the agent's own worker also runs. The
  control plane runs its stored configuration only on the shared worker, which is experimental: no control
  plane release supports it yet, so a setting that only the shared worker runs needs no mark until one does.

When the meaning of a field changes, add a field with a new name instead.

An operator can let one run drop marked settings, for a control plane they cannot upgrade yet:
``agents deploy`` and ``agents serve`` take ``--allow-unsupported-settings``.
"""

import contextlib
import logging
import re
from collections.abc import Collection, Iterator
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final

import httpx
from pydantic import BaseModel

from mistralai.vibe_agents.session_workflow.agent_settings import AgentSettings

if TYPE_CHECKING:
    from mistralai.vibe_agents.agents_client.api_models import AgentConfigurationRequest

MUST_UNDERSTAND_HEADER: Final = "X-Mistral-Must-Understand"
AGENT_CONFIG_VERSION_HEADER: Final = "X-Mistral-Agent-Config-Version"
AGENT_CONFIG_VERSION_2: Final = "2"
MUST_UNDERSTAND_ERROR_TYPE: Final = "must_understand"
IGNORED_FIELDS_HEADER: Final = "X-Mistral-Ignored-Fields"
ALLOW_UNSUPPORTED_SETTINGS_OPTION: Final = "--allow-unsupported-settings"
IGNORED_SETTINGS_WARNING: Final = "The control plane does not support these settings and ignored them"
STORED_COPY_WARNING: Final = (
    "The control plane left these settings out of its stored copy of the agent; the agent's code still applies them"
)

_INDEX = re.compile(r"\[\d+\]")
# The version 1 fields that hold the agent's configuration. A version 2 body sends the agent's settings instead,
# `description` and `connectors` included. Version 2 has no place for the registration's skill catalog, `skills`: its
# `skills` is the setting.
_VERSION_1_CONFIGURATION: Final = (
    "description",
    "skills",
    "harness_config",
    "sandbox_config",
    "connectors",
    "connector_selection",
    "mcp_servers",
)
_DEFAULT_PERMISSION_MODE: Final = "auto"

logger = logging.getLogger(__name__)


class MustUnderstand:
    """Field metadata: the control plane must apply this field, or refuse the request."""

    def __repr__(self) -> str:
        return "MustUnderstand()"


@dataclass(frozen=True)
class MustUnderstandRefusal:
    """A control plane refused settings it must apply and does not know."""

    message: str
    paths: list[str]

    def with_hint(self) -> str:
        """The message, and how to let this run drop the settings instead."""
        if not self.paths:
            return self.message
        # Without list indices: a shell would read `[0]` as a pattern, and the SDK ignores indices anyway.
        settings = dict.fromkeys(_INDEX.sub("", path) for path in self.paths)
        options = " ".join(f"{ALLOW_UNSUPPORTED_SETTINGS_OPTION} {setting}" for setting in settings)
        return f"{self.message} To let this control plane drop them for this run, pass {options}."


def must_understand_request(
    model: BaseModel, *, allow_unsupported: Collection[str] = ()
) -> tuple[dict[str, Any], dict[str, str]]:
    """The JSON body of ``model`` and the must-understand header that goes with it.

    Both come from one dump, so the header lists exactly the marked fields the body sends. An allowed path
    counts only when it names a setting the body sends or a container of such settings. A mark at or under
    an allowed path is left out: the control plane may drop the whole setting. A mark that holds an allowed
    path is narrowed to the settings the body sends inside it, without the allowed one and its containers,
    so allowing one setting never unprotects its siblings.
    """
    # The request models leave out of marked settings the values that mean "not set".
    body = model.model_dump(mode="json", by_alias=False)
    paths: set[str] = set()
    _collect(model, body, "", paths)
    return body, _must_understand_header(body, paths, allow_unsupported)


def agent_settings_request(
    registration: "AgentConfigurationRequest", settings: AgentSettings, *, allow_unsupported: Collection[str] = ()
) -> tuple[dict[str, Any], dict[str, str]]:
    """The body of ``registration`` in configuration version 2, and its headers.

    The agent's settings replace the version 1 configuration fields, flat at the top level next to the
    registration fields. The header marks the same settings as version 1 does, by their version 2 paths, so a
    control plane drops and refuses the same settings in both versions.
    """
    body = registration.model_dump(mode="json", by_alias=False, exclude=set(_VERSION_1_CONFIGURATION))
    paths: set[str] = set()
    _collect(registration, body, "", paths)
    # The names of the variables that hold an MCP server's credential stay on the worker, as in version 1.
    settings_body = settings.model_dump(mode="json", exclude={"mcps": {"__all__": {"auth_header_env_vars"}}})
    paths |= _marked_settings(settings_body)
    body |= settings_body
    return body, {
        **_must_understand_header(body, paths, allow_unsupported),
        AGENT_CONFIG_VERSION_HEADER: AGENT_CONFIG_VERSION_2,
    }


def _marked_settings(settings: dict[str, Any]) -> set[str]:
    """The paths of the settings that version 1 marks, as version 2 names them, when the body sends them."""
    paths = {
        name
        for name in ("permission_policy", "builtins", "connectors")
        if not _is_empty(settings.get(name)) and settings.get(name) is not None
    }
    if settings.get("permission_mode", _DEFAULT_PERMISSION_MODE) != _DEFAULT_PERMISSION_MODE:
        paths.add("permission_mode")
    environment = settings.get("environment")
    if isinstance(environment, dict):
        paths.add("environment.kind")
        for name in ("header_bindings", "access"):
            if not _is_empty(environment.get(name)) and environment.get(name) is not None:
                paths.add(f"environment.{name}")
        # Version 1 marks only a Bashkit sandbox's network: a Mistral sandbox's network is applied by the worker.
        if environment.get("kind") == "bashkit" and environment.get("network") is not None:
            paths.add("environment.network")
    return paths


def _must_understand_header(
    body: dict[str, Any], paths: set[str], allow_unsupported: Collection[str]
) -> dict[str, str]:
    sent = _sent_settings(body, "")
    requested = {_INDEX.sub("", path) for path in allow_unsupported}
    # Only a setting the body sends, or a container of such settings, can be allowed: a path inside a scalar
    # or a typo would otherwise narrow a real mark to nothing.
    allowed = {setting for setting in requested if any(setting in _prefixes(item) for item in sent)}
    for setting in sorted(requested - allowed):
        logger.warning(
            "%s %s names no setting that this request sends, so it is ignored",
            ALLOW_UNSUPPORTED_SETTINGS_OPTION,
            setting,
        )
    for setting in sorted(allowed):
        if not any(_overlaps(path, {setting}) for path in paths):
            logger.warning(
                "%s %s matches no setting that this request asks the control plane to understand, so it changes "
                "nothing",
                ALLOW_UNSUPPORTED_SETTINGS_OPTION,
                setting,
            )
    listed: set[str] = set()
    for path in paths:
        if any(prefix in allowed for prefix in _prefixes(path)):
            continue
        if any(setting.startswith(f"{path}.") for setting in allowed):
            listed |= {inside for inside in sent if inside.startswith(f"{path}.") and not _overlaps(inside, allowed)}
        else:
            listed.add(path)
    return {MUST_UNDERSTAND_HEADER: ", ".join(sorted(listed))}


def must_understand_refusal(response: httpx.Response) -> MustUnderstandRefusal | None:
    """The control plane's refusal of settings it does not know; None for any other response."""
    if response.status_code != httpx.codes.UNPROCESSABLE_ENTITY:
        return None
    with contextlib.suppress(Exception):
        errors = [error for error in response.json()["detail"] if error.get("type") == MUST_UNDERSTAND_ERROR_TYPE]
        if errors:
            return MustUnderstandRefusal(
                message="; ".join(str(error["msg"]) for error in errors),
                paths=sorted({str(path) for error in errors for path in (error.get("ctx") or {}).get("paths", [])}),
            )
    return None


def warn_about_ignored_settings(response: httpx.Response, *, agent_has_code: bool) -> None:
    """Tell the operator which settings a control plane older than this SDK dropped from the request.

    For an agent with code, the control plane drops only settings that the request does not mark: the worker
    applies them from the code, so only the control plane's stored copy lacks them.
    """
    if ignored := response.headers.get(IGNORED_FIELDS_HEADER):
        logger.warning("%s: %s", STORED_COPY_WARNING if agent_has_code else IGNORED_SETTINGS_WARNING, ignored)


def _overlaps(path: str, allowed: set[str]) -> bool:
    """Whether an allowed path is ``path``, holds it, or lies inside it."""
    return any(prefix in allowed for prefix in _prefixes(path)) or any(path in _prefixes(item) for item in allowed)


def _prefixes(path: str) -> Iterator[str]:
    end = path.find(".")
    while end != -1:
        yield path[:end]
        end = path.find(".", end + 1)
    yield path


def _collect(model: BaseModel, sent: dict[str, Any], prefix: str, paths: set[str]) -> None:
    for name, info in type(model).model_fields.items():
        if name not in sent:
            continue
        path = f"{prefix}.{name}" if prefix else name
        value = getattr(model, name)
        marked = any(isinstance(item, MustUnderstand) for item in info.metadata)
        if marked and value != info.get_default(call_default_factory=True) and not _is_empty(value):
            paths.add(path)
        _collect_value(value, sent[name], path, paths)


def _sent_settings(value: Any, path: str) -> set[str]:
    """The path of every setting the body sends, without list indices: its leaves, empty containers included."""
    if isinstance(value, dict) and value:
        return set().union(*(_sent_settings(item, f"{path}.{key}" if path else key) for key, item in value.items()))
    if isinstance(value, list) and value:
        return set().union(*(_sent_settings(item, path) for item in value))
    return {path} if path else set()


def _is_empty(value: Any) -> bool:
    return isinstance(value, dict | list | tuple | set | frozenset) and not value


def _collect_value(value: Any, sent: Any, path: str, paths: set[str]) -> None:
    if isinstance(value, BaseModel) and isinstance(sent, dict):
        _collect(value, sent, path, paths)
    elif isinstance(value, list | tuple) and isinstance(sent, list):
        for item, sent_item in zip(value, sent, strict=False):
            _collect_value(item, sent_item, path, paths)
