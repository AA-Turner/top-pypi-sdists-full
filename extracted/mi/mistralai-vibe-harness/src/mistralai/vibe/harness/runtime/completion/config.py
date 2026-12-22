"""Serializable configuration for the built-in completion providers.

Configuration stores environment-variable names, never credential values or
live provider clients. `build_completion_provider()` reads credentials at the
host boundary and returns a stateless request handler; the Vertex AI and Bedrock
providers read theirs from the environment at each call instead.
"""

import os
from collections.abc import Awaitable, Callable, Mapping
from functools import partial
from typing import Annotated, Literal, LiteralString, cast, get_args

from pydantic import (
    BaseModel,
    Field,
    JsonValue,
    PlainValidator,
    SerializationInfo,
    SerializerFunctionWrapHandler,
    TypeAdapter,
    ValidationError,
    WrapSerializer,
)
from pydantic_core import ErrorDetails, InitErrorDetails, PydanticCustomError

from ...mistral_api import MISTRAL_API_URL_ENV_VARS
from ..http import shown_origin, url_origin
from ..http_pool import HttpTransportPool
from ..logging import get_logger
from .credentials import PerProviderCredentials, ProviderCredentialProvider
from .extensions import (
    CompletionConfigBase,
    UnsupportedCompletionProviderError,
    _completion_extension_response_format,
    _dump_completion_extension,
    _register_completion_extension,
    _reserve_builtin_completion_types,
    _validate_completion_extension,
    resolve_completion_extension,
)
from .models import CompletionError, CompletionFailure
from .profile import REQUIRED_MAX_TOKENS_FALLBACK, CatalogueEntry, WireFormat
from .provider import CompletionProvider
from .providers.anthropic import AnthropicCompletionConfig
from .providers.anthropic_clouds import (
    BedrockAnthropicCompletionConfig,
    VertexAnthropicCompletionConfig,
)
from .providers.gemini import GeminiCompletionConfig
from .providers.mistral import MistralCompletionConfig
from .providers.ollama import OllamaCompletionConfig
from .providers.openai import OpenAICompletionConfig
from .providers.openai_responses import OpenAIResponsesCompletionConfig
from .structured_output import ResponseFormatMapper, build_response_format_payload

logger = get_logger(__name__)

# Gateway tracing header. It never authenticates a request.
CORRELATION_ID_HEADER = "x-internal-correlation-id"
# Where a Mistral completion goes when its config names no `base_url`, as the Mistral SDK does.
DEFAULT_MISTRAL_SERVER_URL = "https://api.mistral.ai"
# The variable that holds a key for Mistral's API. Its value goes only there, unless a config
# names this variable.
MISTRAL_API_KEY_ENV_VAR = "MISTRAL_API_KEY"
# Sent for `MistralCompletionConfig.bypass_guardrails`; the API checks the caller may bypass them.
GUARDRAIL_BYPASS_HEADER = "x-mistral-bypass-guardrails"
# Headers that only the config sets, so a host-supplied value never overrides it.
_MISTRAL_CONFIG_HEADERS = frozenset({"x-affinity", GUARDRAIL_BYPASS_HEADER})
# Host headers that never name the caller.
_NON_IDENTITY_HEADERS = _MISTRAL_CONFIG_HEADERS | {CORRELATION_ID_HEADER}

# The single canonical list of built-in provider config classes. Both the discriminated union type
# below and the reserved-discriminator set are derived from this explicit tuple, not from each
# other, so restructuring the union (an extra Annotated layer, a nested sub-union) cannot silently
# change which types `_BUILTIN_COMPLETION_TYPES` reports.
_BUILTIN_COMPLETION_CONFIG_CLASSES: tuple[type[BaseModel], ...] = (
    MistralCompletionConfig,
    OpenAICompletionConfig,
    OpenAIResponsesCompletionConfig,
    AnthropicCompletionConfig,
    OllamaCompletionConfig,
    VertexAnthropicCompletionConfig,
    BedrockAnthropicCompletionConfig,
    GeminiCompletionConfig,
)

type _BuiltinCompletionConfigValue = (
    MistralCompletionConfig
    | OpenAICompletionConfig
    | OpenAIResponsesCompletionConfig
    | AnthropicCompletionConfig
    | OllamaCompletionConfig
    | VertexAnthropicCompletionConfig
    | BedrockAnthropicCompletionConfig
    | GeminiCompletionConfig
)

type _BuiltinCompletionConfig = Annotated[
    _BuiltinCompletionConfigValue,
    Field(discriminator="type"),
]

_BUILTIN_COMPLETION_CONFIG_ADAPTER = TypeAdapter(_BuiltinCompletionConfig)

_BUILTIN_COMPLETION_TYPES = frozenset(
    cast(str, get_args(config_cls.model_fields["type"].annotation)[0])
    for config_cls in _BUILTIN_COMPLETION_CONFIG_CLASSES
)

# A self-registering extension is validated inside `extensions`, which cannot import this
# module, so hand it the derived set rather than restating the discriminators there.
_reserve_builtin_completion_types(_BUILTIN_COMPLETION_TYPES)


def _completion_config_type(value: object) -> object:
    if isinstance(value, Mapping):
        return value.get("type")
    return getattr(value, "type", None)


class _Hidden:
    """What a config's error shows in place of its input, which may hold a typed key."""

    def __repr__(self) -> str:
        return "<hidden>"


_HIDDEN = _Hidden()


def _hidden_input(value: object) -> object:
    # A key is text: a number, a bool or None stays, for a reader that tells a null from text.
    return value if value is None or isinstance(value, bool | int | float) else _HIDDEN


# The context of a union's tag error that the schema gives, never the input: what a reader
# needs to write the missing tag.
_SCHEMA_CONTEXT = frozenset({"discriminator", "expected_tags"})
# Pydantic's message for a tag no variant takes, which quotes the tag: here it is hidden.
_UNION_TAG_INVALID = (
    "Input tag <hidden> found using {discriminator} does not match any of the expected tags: "
    "{expected_tags}"
)


def _hidden_detail(detail: ErrorDetails) -> InitErrorDetails:
    # The rendered message is the template, so pydantic's own types and a validator's are
    # rebuilt alike, and one that reuses a pydantic type's name needs none of its context.
    # Of the context, only what the schema gives stays.
    context = {
        name: value for name, value in detail.get("ctx", {}).items() if name in _SCHEMA_CONTEXT
    }
    message = (
        _UNION_TAG_INVALID
        if detail["type"] == "union_tag_invalid" and context.keys() == _SCHEMA_CONTEXT
        else detail["msg"]
    )
    return {
        "type": PydanticCustomError(
            cast(LiteralString, detail["type"]), cast(LiteralString, message), context or None
        ),
        "loc": detail["loc"],
        "input": _hidden_input(detail["input"]),
    }


def _without_inputs(error: ValidationError) -> ValidationError:
    """`error` with each text input hidden: its locations, types and messages stay.

    A message is kept as its validator wrote it, so a config's validator must not quote a
    value that may hold a key.
    """
    return ValidationError.from_exception_data(
        error.title, [_hidden_detail(detail) for detail in error.errors(include_url=False)]
    )


def _parsed_completion_config(value: object) -> object:
    """Parse a config; its `ValidationError` hides each text input, at any depth.

    Raised outside the handler, so no traceback or error report chains the error that
    showed them.
    """
    try:
        return _validate_completion_config(value)
    except ValidationError as error:
        hidden = _without_inputs(error)
    raise hidden


def _parse_completion_config_value(value: object) -> object:
    """Parse a config given to a field: a refused `type` raises a `ValidationError` too, whose
    input, unlike the one Pydantic would record for the field, is hidden."""
    try:
        return _parsed_completion_config(value)
    except UnsupportedCompletionProviderError as error:
        refused = ValidationError.from_exception_data(
            "CompletionConfig",
            [{"type": "value_error", "loc": (), "input": _HIDDEN, "ctx": {"error": error}}],
        )
    raise refused


def _validate_completion_config(value: object) -> object:
    type_value = _completion_config_type(value)
    if isinstance(type_value, str):
        extension_cls = resolve_completion_extension(type_value)
        if extension_cls is not None:
            if isinstance(value, extension_cls):
                return value
            return _validate_completion_extension(extension_cls, value)
        if type_value not in _BUILTIN_COMPLETION_TYPES:
            raise UnsupportedCompletionProviderError(type_value)
    return _BUILTIN_COMPLETION_CONFIG_ADAPTER.validate_python(value)


def _serialize_completion_config(
    value: object,
    handler: SerializerFunctionWrapHandler,
    info: SerializationInfo,
) -> object:
    if isinstance(value, CompletionConfigBase):
        return _dump_completion_extension(value, mode=info.mode, context=info.context)
    return handler(value)


# Keep the built-in variants precise while admitting any extension subclass for
# type checkers. The plain validator remains the runtime authority: only
# registered models can cross nested boundaries such as Workflow activity
# inputs, and the base-class arm never gets a Pydantic schema of its own (which
# would otherwise validate an extension down to the base and drop its fields).
type CompletionConfig = Annotated[
    _BuiltinCompletionConfig | CompletionConfigBase,
    PlainValidator(_parse_completion_config_value),
    WrapSerializer(_serialize_completion_config),
]


def completion_config_type(config: CompletionConfig) -> str:
    """Read the `type` discriminator of any completion config, built-in or extension.

    `CompletionConfigBase` deliberately does not declare `type` (a type checker treats a mutable
    field as invariant, so an inherited `str` could not be narrowed to a `Literal` by a subclass),
    so use this instead of attribute access when a value is only known as a `CompletionConfig`.
    """

    type_value = _completion_config_type(config)
    if not isinstance(type_value, str):
        raise AssertionError(f"Completion config {type(config).__name__} has no 'type' string")
    return type_value


def register_completion_provider(config_cls: type[CompletionConfigBase]) -> None:
    """Register a custom config explicitly.

    Defining a `CompletionConfigBase` subclass that declares a `type` discriminator already
    registers it, so this is not needed to make a custom provider usable. It stays for a
    caller that registers a class it did not define, and is idempotent for a class the
    `class` statement already registered.
    """

    _register_completion_extension(config_cls)


def parse_completion_config(value: object) -> CompletionConfig:
    """Validate untrusted host configuration as one supported provider variant.

    A `type` claimed by a registered `CompletionConfigBase` subclass validates
    against that extension's own model instead of the closed built-in union. An
    unrecognized `type` raises `UnsupportedCompletionProviderError`. A `ValidationError`
    hides each text input of the config, where a key may have been typed.
    """

    return cast(CompletionConfig, _parsed_completion_config(value))


_COMPLETION_CONFIG_ADAPTER = TypeAdapter(CompletionConfig)


def serialize_completion_config(
    config: CompletionConfig, *, mode: Literal["json", "python"] = "json"
) -> dict[str, JsonValue]:
    """Dump a `CompletionConfig` through its registry-aware wrap serializer.

    The only correct way to serialize a value of this type: a plain `.model_dump()` on an extension
    instance bypasses whatever alias/context handling this boundary owns. Callers holding a
    `CompletionConfig` (built-in or registered extension) should use this instead of dumping it
    themselves.
    """

    return cast(dict[str, JsonValue], _COMPLETION_CONFIG_ADAPTER.dump_python(config, mode=mode))


def build_completion_provider(
    config: CompletionConfig,
    *,
    http_headers: Mapping[str, str] | None = None,
    catalogue: CatalogueEntry | None = None,
    authorization: Callable[[], Awaitable[str]] | None = None,
    credentials: ProviderCredentialProvider | PerProviderCredentials | None = None,
    http_transport_pool: HttpTransportPool | None = None,
) -> CompletionProvider:
    """Build a provider from host configuration and environment credentials.

    `credentials` is the host's own credential: it replaces the environment key, and a model call
    waits a while for it when the host cannot check it yet. One credential serves a Mistral config
    only, so a host that passes the same one for every config never sends it to another provider.
    `PerProviderCredentials` gives every built-in config but Ollama's, which takes no key, the
    credential of the provider it calls; a provider whose credential holds no key sends none.

    `authorization`, for a Mistral config only, gives the `Authorization` value of each
    request in place of an API key, so a short-lived credential stays valid across retries.
    It cannot be passed with `credentials`.

    `catalogue` is the provider catalogue's entry for the model, when the host
    fetched one; it fits the request's reasoning and Anthropic's max_tokens the
    same way it fits the Session's model facts. A registered extension config
    builds and owns its own provider; it never receives Mistral gateway fields or
    credentials from this function.
    """

    config = parse_completion_config(config)
    if isinstance(config, CompletionConfigBase):
        return config.build_provider()
    return _build_builtin_completion_provider(
        config,
        http_headers,
        catalogue,
        authorization,
        _credential_for(config, credentials),
        http_transport_pool=http_transport_pool,
    )


def _credential_for(
    config: _BuiltinCompletionConfigValue,
    credentials: ProviderCredentialProvider | PerProviderCredentials | None,
) -> ProviderCredentialProvider | None:
    """The host credential `config`'s provider reads, or None for its environment key."""
    if isinstance(config, OllamaCompletionConfig):
        # Ollama takes no key.
        return None
    if isinstance(credentials, PerProviderCredentials):
        try:
            return credentials.for_completion(config)
        except Exception as error:
            error_type = type(error).__name__
        # Host code: its error can carry a secret, so only its type is logged, and the failure
        # is raised outside the handler so that no traceback or error report chains it.
        logger.warning("provider_credential_lookup_failed", error_type=error_type)
        raise CompletionError(
            CompletionFailure(
                kind="provider",
                message="The model provider credential could not be resolved.",
                retryable=False,
            )
        )
    return credentials if isinstance(config, MistralCompletionConfig) else None


def completion_response_format(config: CompletionConfig) -> dict[str, JsonValue] | None:
    """Return the config's `response_format`, the Agent's output type for a custom config.

    A custom config's counts only when it sets `adapter_capabilities.structured_output`: without
    the flag its provider is not known to take one, so the request carries none.
    """

    if response_format_provider(config) is None:
        return None
    if isinstance(config, CompletionConfigBase):
        return _completion_extension_response_format(config)
    return cast(dict[str, JsonValue] | None, config.response_format)


# The payload each wire format takes.
_WIRE_RESPONSE_FORMAT_PROVIDER: dict[WireFormat, str] = {
    WireFormat.MISTRAL: "mistral",
    WireFormat.OPENAI_CHAT: "openai",
    WireFormat.OPENAI_RESPONSES: "openai_responses",
    WireFormat.ANTHROPIC: "anthropic",
    WireFormat.OLLAMA: "ollama",
    WireFormat.GEMINI: "gemini",
}


def response_format_provider(config: CompletionConfig) -> str | None:
    """Name the built-in provider whose `response_format` payload this config takes, or None.

    A config takes the payload of its `adapter_capabilities.wire`; a custom config only when it
    sets `adapter_capabilities.structured_output`, and none without the flag.
    """

    capabilities = type(config).adapter_capabilities
    if isinstance(config, CompletionConfigBase) and not capabilities.structured_output:
        return None
    return _WIRE_RESPONSE_FORMAT_PROVIDER[capabilities.wire]


def response_format_mapper(config: CompletionConfig) -> ResponseFormatMapper | None:
    """Return how a Turn's output type maps to this config's provider payload.

    None for a custom config without `adapter_capabilities.structured_output`: a Turn's output
    type then asks that provider for no format, and the reply is parsed against the type as it
    comes back.
    """

    provider = response_format_provider(config)
    if provider is None:
        return None
    return partial(build_response_format_payload, provider=provider)


def _build_builtin_completion_provider(
    config: _BuiltinCompletionConfigValue,
    http_headers: Mapping[str, str] | None,
    catalogue: CatalogueEntry | None,
    authorization: Callable[[], Awaitable[str]] | None,
    credentials: ProviderCredentialProvider | None = None,
    *,
    http_transport_pool: HttpTransportPool | None = None,
) -> CompletionProvider:
    from .route_profile import compile_completion_profile

    # The route's own format: its reasoning fit to the model, and Anthropic's max_tokens.
    provider_format = compile_completion_profile(
        config, compaction_threshold=None, catalogue=catalogue
    ).profile.format
    reasoning = provider_format.reasoning_setting
    reasoning_support = provider_format.reasoning
    if isinstance(config, MistralCompletionConfig):
        from .providers.mistral import MistralCompletionProvider

        request_headers = {
            name: value
            for name, value in (http_headers or {}).items()
            if name.lower() not in _MISTRAL_CONFIG_HEADERS
        }
        if config.affinity_id is not None:
            request_headers["x-affinity"] = config.affinity_id
        if config.bypass_guardrails:
            request_headers[GUARDRAIL_BYPASS_HEADER] = "true"
        # The compile warns the Session when this drops a configured value.
        own_sampling = provider_format.picks_own_sampling
        return MistralCompletionProvider(
            api_key=(
                None
                if authorization is not None or credentials is not None
                else _mistral_api_key(config, http_headers)
            ),
            model=config.model,
            http_headers=request_headers or None,
            prompt_cache_key=config.prompt_cache_key,
            server_url=config.base_url,
            reasoning=reasoning,
            reasoning_support=reasoning_support,
            api_timeout=config.api_timeout,
            max_tokens=config.max_tokens,
            temperature=None if own_sampling else config.temperature,
            top_p=None if own_sampling else config.top_p,
            retry=config.retry,
            authorization=authorization,
            credentials=credentials,
            http_transport_pool=http_transport_pool,
        )
    if isinstance(config, OpenAICompletionConfig):
        from .providers.openai import OpenAICompletionProvider

        return OpenAICompletionProvider(
            api_key="" if credentials is not None else read_api_key(config.api_key_env_var),
            model=config.model,
            base_url=config.base_url or "https://api.openai.com/v1",
            timeout=config.timeout,
            temperature=config.temperature,
            top_p=config.top_p,
            max_tokens=config.max_tokens,
            prompt_cache_key=config.prompt_cache_key,
            reasoning=reasoning,
            reasoning_support=reasoning_support,
            retry=config.retry,
            tool_result_images=config.tool_result_images,
            http_transport_pool=http_transport_pool,
            reasoning_field=config.reasoning_field,
            credentials=credentials,
        )
    if isinstance(config, OpenAIResponsesCompletionConfig):
        from .providers.openai_responses import OpenAIResponsesCompletionProvider

        return OpenAIResponsesCompletionProvider(
            api_key="" if credentials is not None else read_api_key(config.api_key_env_var),
            model=config.model,
            base_url=config.base_url or "https://api.openai.com/v1",
            timeout=config.timeout,
            temperature=config.temperature,
            top_p=config.top_p,
            max_tokens=config.max_tokens,
            prompt_cache_key=config.prompt_cache_key,
            reasoning=reasoning,
            reasoning_support=reasoning_support,
            reasoning_summary=config.reasoning_summary,
            retry=config.retry,
            http_transport_pool=http_transport_pool,
            credentials=credentials,
        )
    if isinstance(config, AnthropicCompletionConfig):
        from .providers.anthropic import AnthropicCompletionProvider

        return AnthropicCompletionProvider(
            api_key="" if credentials is not None else read_api_key(config.api_key_env_var),
            model=config.model,
            base_url=config.base_url or "https://api.anthropic.com",
            max_tokens=provider_format.wire_max_tokens or REQUIRED_MAX_TOKENS_FALLBACK,
            top_p=config.top_p,
            reasoning=reasoning,
            reasoning_support=reasoning_support,
            retry=config.retry,
            cache_ttl=config.cache_ttl,
            http_transport_pool=http_transport_pool,
            credentials=credentials,
        )
    if isinstance(config, VertexAnthropicCompletionConfig | BedrockAnthropicCompletionConfig):
        from .providers.anthropic_clouds import (
            BedrockAnthropicCompletionProvider,
            VertexAnthropicCompletionProvider,
        )

        max_tokens = provider_format.wire_max_tokens or REQUIRED_MAX_TOKENS_FALLBACK
        if isinstance(config, VertexAnthropicCompletionConfig):
            return VertexAnthropicCompletionProvider(
                project_id=config.project_id,
                region=config.region,
                access_token_env_var=config.access_token_env_var,
                model=config.model,
                base_url=config.base_url,
                max_tokens=max_tokens,
                reasoning=reasoning,
                reasoning_support=reasoning_support,
                retry=config.retry,
                cache_ttl=config.cache_ttl,
                http_transport_pool=http_transport_pool,
                credentials=credentials,
            )
        return BedrockAnthropicCompletionProvider(
            region=config.region,
            api_key_env_var=config.api_key_env_var,
            model=config.model,
            base_url=config.base_url,
            max_tokens=max_tokens,
            reasoning=reasoning,
            reasoning_support=reasoning_support,
            retry=config.retry,
            cache_ttl=config.cache_ttl,
            http_transport_pool=http_transport_pool,
            credentials=credentials,
        )
    if isinstance(config, GeminiCompletionConfig):
        from .providers.gemini import GeminiCompletionProvider

        return GeminiCompletionProvider(
            api_key="" if credentials is not None else read_api_key(config.api_key_env_var),
            model=config.model,
            base_url=config.base_url,
            timeout=config.timeout,
            temperature=config.temperature,
            top_p=config.top_p,
            max_tokens=config.max_tokens,
            reasoning=reasoning,
            reasoning_support=reasoning_support,
            retry=config.retry,
            http_transport_pool=http_transport_pool,
            credentials=credentials,
        )
    if isinstance(config, OllamaCompletionConfig):
        from .providers.ollama import OllamaCompletionProvider

        return OllamaCompletionProvider(
            model=config.model,
            base_url=config.base_url,
            timeout=config.timeout,
            temperature=config.temperature,
            reasoning=reasoning,
            reasoning_support=reasoning_support,
            retry=config.retry,
            http_transport_pool=http_transport_pool,
        )
    raise AssertionError(f"Unexpected completion config after validation: {type(config).__name__}")


def _mistral_api_key(
    config: MistralCompletionConfig, http_headers: Mapping[str, str] | None
) -> str | None:
    """Return None when identity headers authenticate the call."""

    if _host_names_the_caller(http_headers):
        return None
    if (value := first_set_env_value(*mistral_api_key_env_vars(config))) is not None:
        return value
    raise KeyError(mistral_api_key_unset_message(config))


def mistral_api_key_env_vars(config: MistralCompletionConfig) -> tuple[str, ...]:
    """The variables a Mistral route reads its key from, in order: the first one set wins.

    On Mistral's API, read `resolved_api_key_env_var`, then `MISTRAL_API_KEY`. Another
    `base_url` reads only `resolved_api_key_env_var`, so `MISTRAL_API_KEY` reaches it only
    when `api_key_env_var` names it.
    """

    name = config.resolved_api_key_env_var
    if name != MISTRAL_API_KEY_ENV_VAR and accepts_mistral_api_key(config):
        return (name, MISTRAL_API_KEY_ENV_VAR)
    return (name,)


def accepts_mistral_api_key(config: MistralCompletionConfig) -> bool:
    """Whether `config`'s route may receive `MISTRAL_API_KEY`.

    The one rule for who may receive it: Mistral's API, or the endpoint of a config that names
    `MISTRAL_API_KEY` itself.
    """

    return config.resolved_api_key_env_var == MISTRAL_API_KEY_ENV_VAR or _is_mistral_api(
        config.base_url
    )


def first_set_env_value(*names: str) -> str | None:
    """The stripped value of the first variable in `names` that is set and not blank."""

    for name in names:
        if value := os.environ.get(name, "").strip():
            return value
    return None


def mistral_api_key_unset_message(config: MistralCompletionConfig) -> str:
    """Why a Mistral route has no key, naming the variable to set."""

    name = config.resolved_api_key_env_var
    if accepts_mistral_api_key(config):
        return _unset_variable_message(name)
    endpoint = shown_origin(config.base_url or DEFAULT_MISTRAL_SERVER_URL)
    return (
        f"{name} is not set. Set it to the key for {endpoint}: {MISTRAL_API_KEY_ENV_VAR} goes "
        f"only to Mistral's API. To send {MISTRAL_API_KEY_ENV_VAR} to {endpoint} anyway, pass "
        f"api_key_env_var='{MISTRAL_API_KEY_ENV_VAR}'; on a deployed worker, that sends the "
        "worker's own Mistral credential there."
    )


def is_public_mistral_api(base_url: str | None) -> bool:
    """Whether `base_url` is a public server of Mistral's API; none or blank is the default one.

    A URL with no readable origin is not one.
    """

    try:
        return url_origin(base_url or DEFAULT_MISTRAL_SERVER_URL) in _MISTRAL_API_ORIGINS
    except ValueError:
        return False


def _is_mistral_api(base_url: str | None) -> bool:
    """Whether `base_url` is Mistral's API.

    That is none or blank, the origin of one of its public servers, or the origin of the
    install that `MISTRAL_API_URL_ENV_VARS` names, whose keys a user holds as `MISTRAL_API_KEY`.
    """

    origin = url_origin(base_url or DEFAULT_MISTRAL_SERVER_URL)
    if origin in _MISTRAL_API_ORIGINS:
        return True
    install = first_set_env_value(*MISTRAL_API_URL_ENV_VARS)
    if install is None:
        return False
    try:
        return origin == url_origin(install)
    except ValueError:
        # An install URL with no readable origin names no host, so no key goes to it. The fault
        # is in that variable, not in this config, whose own key may well be set.
        return False


# The servers of Mistral's API, as the Mistral SDK lists them in `SERVERS`. Listed here, since
# the oldest SDK this package supports (mistralai 2.6.0) lists only the first.
_MISTRAL_API_ORIGINS = frozenset(
    url_origin(server)
    for server in (
        DEFAULT_MISTRAL_SERVER_URL,
        "https://api.eu.mistral.ai",
        "https://api.us.mistral.ai",
    )
)


def _host_names_the_caller(http_headers: Mapping[str, str] | None) -> bool:
    """Whether a Host's headers name the caller of a Mistral request, in place of a credential.

    The one rule for every request of a Mistral route: the completion, its credential choice,
    and the model catalogue lookup. A correlation header and a header that the config owns
    name nobody.
    """

    return any(name.lower() not in _NON_IDENTITY_HEADERS for name in (http_headers or {}))


def read_api_key(name: str) -> str:
    if (value := first_set_env_value(name)) is not None:
        return value
    raise KeyError(_unset_variable_message(name))


def _unset_variable_message(name: str) -> str:
    return f"Required environment variable is not set: {name}"


__all__ = [
    "CORRELATION_ID_HEADER",
    "DEFAULT_MISTRAL_SERVER_URL",
    "AnthropicCompletionConfig",
    "BedrockAnthropicCompletionConfig",
    "CompletionConfig",
    "GeminiCompletionConfig",
    "MistralCompletionConfig",
    "OllamaCompletionConfig",
    "OpenAICompletionConfig",
    "OpenAIResponsesCompletionConfig",
    "VertexAnthropicCompletionConfig",
    "accepts_mistral_api_key",
    "build_completion_provider",
    "completion_config_type",
    "completion_response_format",
    "first_set_env_value",
    "is_public_mistral_api",
    "mistral_api_key_env_vars",
    "mistral_api_key_unset_message",
    "parse_completion_config",
    "read_api_key",
    "register_completion_provider",
    "response_format_mapper",
    "response_format_provider",
    "serialize_completion_config",
]
