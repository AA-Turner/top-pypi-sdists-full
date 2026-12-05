"""Provider types: what `cmpnd providers add` and ``cmpnd.Client.add_provider`` ask for.

A user adds a provider by its type, such as ``openai`` or ``bedrock``, and gives only
the fields that type needs. This module turns a type and those fields into the body
that ``POST /api/v1/org/credentials`` takes: a ``preset``, an ``api_base`` and, rarely,
``protocols``. The CLI and the Client both call it, so the two surfaces ask for the
same things and send the same body.

Serve holds the preset table (``credentialPresets`` in
``serve/internal/web/credentials_lm.go``) and fills each preset's endpoint and
protocols. This module copies only each type's name, its label and its endpoint's
host, for two jobs: to know which names are types, and to name the provider of a
listed endpoint. ``tests/test_provider_types.py`` holds the copy to serve's table.

A type this module does not know goes to serve as a preset name, so a preset that a
newer serve adds works from an older SDK, and serve refuses a name it does not know.

Every function here takes no key and returns no key.
"""

from __future__ import annotations

import dataclasses
import re
import typing
import urllib.parse

#: The type for any endpoint that answers OpenAI's chat API at a URL the user gives,
#: such as vLLM, a LiteLLM proxy or Ollama.
OPENAI_COMPATIBLE = "openai-compatible"

#: Serve's presets that name only a kind of self-hosted endpoint. Each one is the
#: OpenAI-compatible type under another name, as the add-provider form offers them.
OPENAI_COMPATIBLE_ALIASES = ("hosted_vllm", "openai_like", "litellm_proxy", "ollama", "ollama_chat")

#: The protocols a provider's endpoint may serve, spelled as the platform spells them.
PROTOCOLS = ("chat_completions", "responses", "converse", "system_one")

#: The shapes of a provider's model list the platform reads, and ``none`` for a provider
#: whose list it does not read. Each is named for the provider whose list has that shape.
MODEL_LIST_PROTOCOLS = (
    "openai",
    "anthropic",
    "openrouter",
    "together_ai",
    "fireworks_ai",
    "bedrock",
    "typesafe",
    "none",
)

_BEDROCK = "bedrock"
_AZURE = "azure"

# An AWS region, such as us-east-1, eu-central-2 or us-gov-west-1.
_REGION = re.compile(r"^[a-z]{2}(-[a-z]+)+-\d+$")


@dataclasses.dataclass(frozen=True)
class ProviderType:
    """One provider type: its name, its label, and where its key is spent.

    ``host`` is the host of the provider's published endpoint, or empty when the
    endpoint is the user's own. ``needs`` names the field that type cannot do
    without: ``"base_url"``, ``"region"`` or empty.
    """

    name: str
    label: str
    host: str = ""
    needs: str = ""


#: The provider types, in the order the add-provider form lists them.
TYPES: tuple[ProviderType, ...] = (
    ProviderType("openai", "OpenAI", "api.openai.com"),
    ProviderType("anthropic", "Anthropic", "api.anthropic.com"),
    ProviderType("openrouter", "OpenRouter", "openrouter.ai"),
    ProviderType("gemini", "Google Gemini", "generativelanguage.googleapis.com"),
    ProviderType("groq", "Groq", "api.groq.com"),
    ProviderType("deepseek", "DeepSeek", "api.deepseek.com"),
    ProviderType("xai", "xAI", "api.x.ai"),
    ProviderType("mistral", "Mistral", "api.mistral.ai"),
    ProviderType("together_ai", "Together AI", "api.together.xyz"),
    ProviderType("fireworks_ai", "Fireworks AI", "api.fireworks.ai"),
    ProviderType("lunaroute", "LunaRoute", "gw.lunaroute.com"),
    ProviderType("typesafe", "TypeSafe", "api.typesafe.ai"),
    ProviderType(_BEDROCK, "Amazon Bedrock", needs="region"),
    ProviderType(_AZURE, "Azure OpenAI", needs="base_url"),
    ProviderType(OPENAI_COMPATIBLE, "OpenAI-compatible", needs="base_url"),
)

_BY_NAME = {t.name: t for t in TYPES}


class ProviderTypeError(ValueError):
    """The type and fields do not describe a provider. The message names what to give.

    The message never holds a key, because nothing in this module receives one.
    """


#: How the CLI spells each field in a refusal.
CLI_SPELLING = {
    "type": "--type",
    "base_url": "--base-url",
    "region": "--region",
    "protocols": "--protocol",
    "model_list_protocol": "--model-list-protocol",
}

#: How ``cmpnd.Client.add_provider`` spells each field in a refusal.
CLIENT_SPELLING = {
    "type": "type=",
    "base_url": "base_url=",
    "region": "region=",
    "protocols": "protocols=",
    "model_list_protocol": "model_list_protocol=",
}


def names() -> list[str]:
    """The type names a user may give, in the form's order."""
    return [t.name for t in TYPES]


def resolve(name: str, type_name: str | None, spelling: dict[str, str]) -> str:
    """The type a provider named ``name`` is added as.

    ``type_name`` wins when given. Otherwise the type is ``name`` when a type has that
    name, so ``cmpnd providers add openai`` needs nothing else. An alias of the
    OpenAI-compatible type resolves to it.
    """
    chosen = (type_name or "").strip()
    if not chosen:
        if name in _BY_NAME or name in OPENAI_COMPATIBLE_ALIASES:
            chosen = name
        else:
            raise ProviderTypeError(
                f"no provider type is named {name!r}, so give one with {spelling['type']}. "
                f"The types are {', '.join(names())}. For your own endpoint, such as vLLM, a LiteLLM "
                f"proxy or Ollama, give {spelling['type']} {OPENAI_COMPATIBLE} and its {spelling['base_url']}."
            )
    if chosen in OPENAI_COMPATIBLE_ALIASES:
        return OPENAI_COMPATIBLE
    return chosen


def bedrock_base_url(region: str) -> str:
    """Amazon Bedrock's native endpoint in ``region``."""
    return f"https://bedrock-runtime.{region}.amazonaws.com"


def seal_body(
    name: str,
    *,
    type_name: str | None = None,
    base_url: str | None = None,
    region: str | None = None,
    protocols: list[str] | None = None,
    model_list_protocol: str | None = None,
    spelling: dict[str, str],
) -> dict[str, typing.Any]:
    """The seal body for a provider named ``name``, without its key.

    Fields are sent only when there is one: serve fills an absent ``api_base`` from the
    preset, and an empty string is a malformed URL rather than an absent one. The
    OpenAI-compatible type states the ``openai`` model list protocol unless the caller
    states another, because its endpoint serves OpenAI's model list. Raises
    :class:`ProviderTypeError` when the type and fields disagree.
    """
    name = (name or "").strip()
    if not name:
        raise ProviderTypeError("give the provider a name, such as openai or my-vllm.")
    chosen = resolve(name, type_name, spelling)
    known = _BY_NAME.get(chosen)
    base_url = (base_url or "").strip()
    region = (region or "").strip()

    if region and chosen != _BEDROCK:
        raise ProviderTypeError(f"{spelling['region']} belongs to the {_BEDROCK} type, and this provider is {chosen}.")
    if region and base_url:
        raise ProviderTypeError(
            f"give {spelling['region']} or {spelling['base_url']}, not both: the region names the base URL."
        )
    if region:
        if not _REGION.match(region):
            raise ProviderTypeError(f"{region!r} is not an AWS region, such as us-east-1.")
        base_url = bedrock_base_url(region)

    if known is not None and known.needs and not base_url:
        if known.needs == "region":
            raise ProviderTypeError(
                f"the {chosen} type needs {spelling['region']}, such as us-east-1, because its base URL "
                f"names the AWS region. {spelling['base_url']} works too, for another Bedrock endpoint."
            )
        raise ProviderTypeError(
            f"the {chosen} type needs {spelling['base_url']}: the URL of your endpoint, up to /v1. "
            f"The platform adds /chat/completions."
        )

    body: dict[str, typing.Any] = {"name": name}
    if chosen != OPENAI_COMPATIBLE:
        body["preset"] = chosen
    if base_url:
        body["api_base"] = base_url
    if protocols:
        unknown = [p for p in protocols if p not in PROTOCOLS]
        if unknown:
            raise ProviderTypeError(
                f"{', '.join(unknown)} is not a protocol; the protocols are {', '.join(PROTOCOLS)}."
            )
        body["protocols"] = list(dict.fromkeys(protocols))
    stated = (model_list_protocol or "").strip()
    if stated:
        if stated not in MODEL_LIST_PROTOCOLS:
            raise ProviderTypeError(
                f"{stated!r} is not a model list protocol for {spelling['model_list_protocol']}; "
                f"the model list protocols are {', '.join(MODEL_LIST_PROTOCOLS)}."
            )
        body["model_list_protocol"] = stated
    elif chosen == OPENAI_COMPATIBLE:
        body["model_list_protocol"] = "openai"
    return body


#: Where serve's answer says a credential's model list protocol came from, as the
#: confirmation words it. A protocol the caller stated needs no source.
_MODEL_LIST_SOURCES = {"preset": "from its preset", "host": "from its host", "kept": "as before"}


def confirmation(lead: str, answer: typing.Any, body: dict[str, typing.Any]) -> str | None:
    """One line naming a sealed provider's protocols and model list protocol.

    ``lead`` opens the line, such as ``"Added provider openai"``. ``answer`` is serve's
    answer to the seal and ``body`` the seal body without its key. It answers None when
    the answer states no model list protocol, as an older server's does. A server whose
    credential service cannot save a model list protocol answers the source
    ``unsupported``, and the line says the platform does not list the provider's models.
    """
    if not isinstance(answer, dict):
        return None
    model_list = str(answer.get("model_list_protocol") or "")
    source = str(answer.get("model_list_protocol_source") or "")
    protocols = answer.get("protocols") or body.get("protocols") or []
    served = f"protocols {', '.join(protocols)}" if protocols else "the protocols its host implies"
    if source == "unsupported":
        return (
            f"{lead} with {served}. The platform cannot save a model list protocol yet, "
            "so it does not list this provider's models."
        )
    if not model_list:
        return None
    if model_list != "none":
        said = f"model list protocol {model_list}"
        if source in _MODEL_LIST_SOURCES:
            said += f", {_MODEL_LIST_SOURCES[source]}"
        return f"{lead} with {served} and {said}."
    line = f"{lead} with {served} and no model list."
    if source == "none":
        from .cli.commands.top import hint_credentials

        name = str(answer.get("name") or body.get("name") or body.get("target") or "NAME")
        hint = hint_credentials("model-list-protocol", name, "--set", "openai")
        line += f" If its endpoint serves a model list, set its shape with `{hint}`."
    return line


def rotation_body(name: str) -> dict[str, typing.Any]:
    """The seal body that replaces the key of the provider ``name`` and keeps everything else.

    It names no address and no protocols. The platform keeps the provider's stored base URL
    and the protocols an owner stated, so a caller who reads only the scheme and host of
    the base URL never sends that shorter address back.
    """
    return {"kind": "lm", "name": name}


def label(api_base: str | None, protocols: list[str] | tuple[str, ...] | None) -> str:
    """The provider a key reaches, as a person names it, from the host it is spent at.

    It follows serve's ``ProviderLabel`` and reads only the scheme and host, so a member,
    who sees no more of the address, reads the same label as an owner.
    """
    hosted = _type_at(_host(api_base or ""))
    if hosted:
        return hosted.label
    protocols = protocols or ()
    if "chat_completions" in protocols:
        return "OpenAI-compatible"
    if "system_one" in protocols:
        return "System One endpoint"
    return "Custom endpoint"


def recognized(name: str, type_name: str, api_base: str | None) -> str | None:
    """A line saying whose endpoint ``api_base`` is, when it belongs to a type other than ``type_name``.

    The provider keeps the name and the type it was given, so the line says so, and the
    next command finds the provider by the name the user typed. It answers None for an
    address no type claims, or one at the chosen type's own host.
    """
    host = _host(api_base or "")
    hosted = _type_at(host)
    if hosted and hosted.name != type_name:
        return f"{host} is {hosted.label}'s endpoint. The provider keeps the name {name} and the type {type_name}."
    return None


def _type_at(host: str) -> ProviderType | None:
    """The provider type whose endpoints live at ``host``, or None."""
    if not host:
        return None
    for t in TYPES:
        if t.host and t.host == host:
            return t
    if host.startswith("bedrock-runtime.") and host.endswith(".amazonaws.com"):
        return _BY_NAME[_BEDROCK]
    if host.endswith(".openai.azure.com") or host.endswith(".cognitiveservices.azure.com"):
        return _BY_NAME[_AZURE]
    return None


def _host(address: str) -> str:
    try:
        return (urllib.parse.urlsplit(address).hostname or "").lower()
    except ValueError:
        return ""
