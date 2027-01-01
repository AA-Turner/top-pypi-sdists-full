"""Bedrock model wrapper that enables Anthropic-style prompt caching.

agno's stock :class:`~agno.models.aws.bedrock.AwsBedrock` (boto3 ``converse``)
reads ``cacheReadInputTokens`` / ``cacheWriteInputTokens`` from responses but
never emits a ``cachePoint`` block, so nothing is ever cached. Without caching,
the large static prefix (system prompt + tool definitions) is re-billed at full
input price on every turn of an agentic run - the root cause of runaway run
costs on Bedrock.

This subclass injects a ``cachePoint`` breakpoint into the ``system`` block and
the ``toolConfig.tools`` list so the static prefix is cached. Bearer-token auth
(Bedrock API keys) is supported per-client via ``aws_bearer_token`` - unlike
``agno.models.aws.claude.Claude``, which requires IAM credentials.

Bedrock rejects ``cachePoint`` on models that do not support prompt caching, so
injection is gated by model id: Claude caches system, messages and tools; Amazon
Nova caches system and messages only (a ``cachePoint`` inside ``toolConfig.tools``
is a ValidationException on Nova).
"""

import json
from dataclasses import dataclass, field
from os import getenv
from typing import Any, Dict, List, Optional, Tuple

from boto3 import client as AwsClient
from botocore import UNSIGNED
from botocore.config import Config as BotocoreConfig

from agno.models.aws.bedrock import AwsBedrock
from agno.models.message import Message
from agno.utils.log import log_error

from xpander_sdk.modules.backend.frameworks._cache_split import (
    resolve_volatile,
    split_system_text,
)
from xpander_sdk.modules.backend.utils.prompt_budget import log_wire_budget

# Bedrock model families that accept a ``cachePoint`` block in system + messages.
_CACHE_SUPPORTED_MODELS = ("claude", "nova", "ergo")
# ... and inside ``toolConfig.tools`` - Anthropic only.
_TOOL_CACHE_SUPPORTED_MODELS = ("claude",)

_CACHE_POINT = {"cachePoint": {"type": "default"}}

# Bedrock Converse rejects any ``{"text": ""}`` (empty / whitespace-only) content
# block with ``ValidationException: messages: text content blocks must be
# non-empty``. agno's serializer can emit these for a user/assistant message
# whose ``content`` is an empty string and which has no tool_calls/images. It
# also rejects an empty ``content`` array, so a block dropped down to nothing
# must be backfilled with a minimal placeholder.
_EMPTY_TEXT_PLACEHOLDER = {"text": "."}


def _is_empty_text_block(block: Any) -> bool:
    """True for a ``{"text": ...}`` block whose value is empty / whitespace-only."""
    if not isinstance(block, dict) or "text" not in block:
        return False
    value = block["text"]
    return value is None or str(value).strip() == ""


def _sanitize_empty_text_blocks(content_blocks: Any) -> None:
    """Drop empty text blocks from a Converse content list, in place.

    Removes every ``{"text": ""}`` / whitespace-only text block. If that empties
    the list, leaves a single minimal placeholder so Bedrock does not reject an
    empty ``content`` array. Non-text blocks (toolUse, toolResult, json, image,
    document) are left untouched.
    """
    if not isinstance(content_blocks, list):
        return
    kept = [b for b in content_blocks if not _is_empty_text_block(b)]
    if not kept:
        kept = [dict(_EMPTY_TEXT_PLACEHOLDER)]
    content_blocks[:] = kept


# Bedrock ``converse`` is non-streaming: the socket read blocks until the FULL
# response body lands, which on large structured-output / big-context turns
# easily exceeds botocore's 60s default read_timeout -> "Read timeout on
# endpoint URL". agno's stock AwsBedrock builds its boto3/aioboto3 client with
# no botocore Config, so that 60s default applies and its retry layer just
# re-hits the same wall. Mirror the 12h read budget the other providers use
# (agno.py LLM_REQUEST_TIMEOUT_SECONDS); keep a short connect budget since
# establishing the TCP/TLS connection should be fast. Defined locally (not
# imported from agno.py) to avoid a circular import - agno.py imports this
# module.
BEDROCK_READ_TIMEOUT_SECONDS = 12 * 60 * 60  # 43200s, matches other providers
BEDROCK_CONNECT_TIMEOUT_SECONDS = 60


def _split_system_blocks(
    blocks: List[Dict[str, Any]], volatile: Optional[str]
) -> List[Dict[str, Any]]:
    """Insert a cachePoint between the stable instructions and the per-request tail.

    Returns *blocks* untouched when there is nothing worth splitting; the
    concatenated text is identical either way. A split request sits at the
    four-breakpoint ceiling (tools, system-stable, system-tail, last message) -
    do not add a fifth.
    """
    for position, block in enumerate(blocks):
        if not isinstance(block, dict):
            continue
        split = split_system_text(block.get("text"), volatile)
        if not split:
            continue
        stable, tail = split
        return (
            blocks[:position]
            + [{"text": stable}, dict(_CACHE_POINT), {"text": tail}]
            + blocks[position + 1 :]
        )
    return blocks


def _bedrock_client_config(unsigned: bool = False) -> BotocoreConfig:
    """botocore Config lifting the per-request read timeout off the 60s default.

    retries are left at the botocore default - agno's ``Model.retries`` (3, with
    exponential backoff) already owns provider-level retry; we only lift the
    per-attempt timeout so a single long call doesn't trip the 60s wall.
    ``unsigned`` disables SigV4 for the bearer-token path, where auth is a
    per-client Authorization header instead of AWS credentials.
    """
    kwargs: Dict[str, Any] = {
        "read_timeout": BEDROCK_READ_TIMEOUT_SECONDS,
        "connect_timeout": BEDROCK_CONNECT_TIMEOUT_SECONDS,
    }
    if unsigned:
        kwargs["signature_version"] = UNSIGNED
    return BotocoreConfig(**kwargs)


_BEDROCK_CONFIG = _bedrock_client_config()
_BEDROCK_CONFIG_UNSIGNED = _bedrock_client_config(unsigned=True)


def _register_bearer_auth(events: Any, model: "CachingAwsBedrock") -> None:
    """Register the bearer auth hook per-client (never os.environ); idempotent.

    The hook binds the model, not the token string, so a token reassigned on the
    model after client construction is honored on the next request.
    """

    def _add_bearer_header(request: Any, **_: Any) -> None:
        request.headers["Authorization"] = f"Bearer {model.aws_bearer_token}"

    events.register(
        "before-send.bedrock-runtime",
        _add_bearer_header,
        unique_id="xpander-bedrock-bearer",
    )


# The install's own application inference profiles, {"<model id>": "<profile ARN>"}.
INFERENCE_PROFILES_ENV = "BEDROCK_INFERENCE_PROFILES"


def inference_profile_for(model_id: Optional[str]) -> Optional[str]:
    """The inference profile ARN this install calls *model_id* through, or None."""
    raw = (getenv(INFERENCE_PROFILES_ENV) or "").strip()
    if not raw or not model_id:
        return None
    try:
        profiles = json.loads(raw)
    except ValueError:
        profiles = None
    if not isinstance(profiles, dict):
        log_error(
            f"{INFERENCE_PROFILES_ENV} is not a JSON object of model id to profile ARN"
        )
        return None
    wanted = model_id.strip().lower()
    for name, arn in profiles.items():
        if name.strip().lower() == wanted and isinstance(arn, str):
            return arn.strip() if arn.strip().startswith("arn:") else None
    return None


def _register_inference_profile(events: Any) -> None:
    """Swap the model id for its inference profile on the request only.

    ``model.id`` keeps the model's name, which prompt caching, pricing and
    metrics read; a bare profile ARN names no model.
    """

    def _use_profile(params: Dict[str, Any], **_: Any) -> Optional[Dict[str, Any]]:
        arn = inference_profile_for(params.get("modelId"))
        return {**params, "modelId": arn} if arn else None

    events.register(
        "provide-client-params.bedrock-runtime",
        _use_profile,
        unique_id="xpander-bedrock-inference-profile",
    )


class _ClientContext:
    """Async CM that registers the per-client hooks on the inner client's own emitter.

    Registration must be per-client, never on a reusable session emitter: the
    constant unique_id dedupes there, so a second model sharing the session
    would silently send the first model's token.
    """

    def __init__(self, client_cm: Any, model: "CachingAwsBedrock") -> None:
        self._client_cm = client_cm
        self._model = model

    async def __aenter__(self) -> Any:
        client = await self._client_cm.__aenter__()
        _register_inference_profile(client.meta.events)
        if self._model.aws_bearer_token:
            _register_bearer_auth(client.meta.events, self._model)
        return client

    async def __aexit__(self, *exc_info: Any) -> Any:
        return await self._client_cm.__aexit__(*exc_info)


@dataclass
class CachingAwsBedrock(AwsBedrock):
    """``AwsBedrock`` that caches the static prefix (system + tools).

    One client carries one credential: do not share a prebuilt ``client`` across
    models with different ``aws_bearer_token`` values (the auth unit is the client).
    """

    # Per-request system tail, set by the agno builder once additional_context is
    # final. Splitting on it keeps the stable instructions cacheable across turns.
    xp_volatile_system: Optional[str] = None

    # Bedrock API-key bearer token, applied per-client (see _register_bearer_auth).
    # repr=False keeps the credential out of tracebacks and loguru diagnose output.
    aws_bearer_token: Optional[str] = field(default=None, repr=False)

    # Explicit bedrock-runtime endpoint (VPC endpoints / on-prem gateways). None
    # keeps botocore's own resolution, including AWS_ENDPOINT_URL_* env support.
    endpoint_url: Optional[str] = None

    def __post_init__(self) -> None:
        """A profile exists in one region only, so its calls go to that region unless an endpoint is pinned."""
        super().__post_init__()
        arn = inference_profile_for(self.id) or ""
        pinned = self.endpoint_url or getenv("AWS_ENDPOINT_URL_BEDROCK_RUNTIME")
        if arn.count(":") >= 5 and not pinned:
            self.aws_region = arn.split(":")[3]

    def get_client(self) -> AwsClient:
        """The sync client, calling a model through the install's inference profile."""
        client = self._build_client()
        _register_inference_profile(client.meta.events)
        return client

    def _build_client(self) -> AwsClient:
        """Build the sync bedrock-runtime client with a lifted read timeout.

        Faithful copy of ``AwsBedrock.get_client`` (agno 2.9.0) with
        ``config=_bedrock_client_config()`` injected into every client
        constructor. We can't call ``super()`` and retrofit the config: the base
        returns an already-built client with no seam to attach a Config. Adds
        ``endpoint_url`` passthrough and per-client bearer-token auth.
        """
        # When using a boto3 session, always recreate the client so
        # session credentials can be refreshed (IAM roles, EKS, STS).
        if not self.session and self.client is not None:
            # Covers caller-prebuilt clients too; unique_id makes re-registration a no-op.
            if self.aws_bearer_token:
                _register_bearer_auth(self.client.meta.events, self)
            return self.client

        # Return directly (not via self.client) so concurrent callers
        # on the same model instance each get their own client.
        if self.session:
            # Bearer auth still applies with a caller-provided session: unsigned
            # config plus the per-client Authorization hook.
            config = (
                _BEDROCK_CONFIG_UNSIGNED if self.aws_bearer_token else _BEDROCK_CONFIG
            )
            client = self.session.client(
                "bedrock-runtime",
                region_name=self.aws_region or self.session.region_name,
                endpoint_url=self.endpoint_url,
                config=config,
            )
            if self.aws_bearer_token:
                _register_bearer_auth(client.meta.events, self)
            return client

        self.aws_region = self.aws_region or getenv("AWS_REGION")

        if self.aws_bearer_token:
            self.client = AwsClient(
                service_name="bedrock-runtime",
                region_name=self.aws_region,
                endpoint_url=self.endpoint_url,
                config=_BEDROCK_CONFIG_UNSIGNED,
            )
            _register_bearer_auth(self.client.meta.events, self)
            return self.client

        self.aws_access_key_id = self.aws_access_key_id or getenv("AWS_ACCESS_KEY_ID")
        self.aws_secret_access_key = self.aws_secret_access_key or getenv(
            "AWS_SECRET_ACCESS_KEY"
        )
        self.aws_session_token = self.aws_session_token or getenv("AWS_SESSION_TOKEN")

        if self.aws_sso_auth:
            self.client = AwsClient(
                service_name="bedrock-runtime",
                region_name=self.aws_region,
                endpoint_url=self.endpoint_url,
                config=_BEDROCK_CONFIG,
            )
        else:
            if not self.aws_access_key_id or not self.aws_secret_access_key:
                # Deployment-level bearer auth (AWS_BEARER_TOKEN_BEDROCK env) has
                # no access/secret key, so this branch is expected - log at the
                # same level agno does but don't treat it as fatal.
                log_error(
                    "AWS credentials not found. Please set AWS_ACCESS_KEY_ID and "
                    "AWS_SECRET_ACCESS_KEY environment variables or provide a boto3 "
                    "session."
                )

            self.client = AwsClient(
                service_name="bedrock-runtime",
                region_name=self.aws_region,
                aws_access_key_id=self.aws_access_key_id,
                aws_secret_access_key=self.aws_secret_access_key,
                aws_session_token=self.aws_session_token,
                endpoint_url=self.endpoint_url,
                config=_BEDROCK_CONFIG,
            )
        return self.client

    def get_async_client(self):
        """Build the async bedrock-runtime client with a lifted read timeout.

        Faithful copy of ``AwsBedrock.get_async_client`` (agno 2.9.0) with
        ``config=_bedrock_client_config()`` injected. This is the path that
        matters most: the SDK's default agno run is async, so the observed
        read-timeouts originate here. aioboto3's ``session.client`` forwards
        ``config`` to botocore.
        """
        try:
            import aioboto3
        except ImportError:
            raise ImportError(
                "`aioboto3` not installed. Please install using `pip install "
                "aioboto3` for async support."
            )

        # When using a boto3 session, create the aioboto3 session from it
        # so that session credentials (IAM roles, EKS, STS) are respected.
        if self.session:
            # Use local variables (not self.async_session) so concurrent
            # callers each get their own session and client.
            if self.aws_bearer_token:
                # Bearer auth needs no session credentials: unsigned config
                # plus the per-client Authorization hook.
                async_session = aioboto3.Session(
                    region_name=self.aws_region or self.session.region_name,
                )
                return _ClientContext(
                    async_session.client(
                        "bedrock-runtime",
                        endpoint_url=self.endpoint_url,
                        config=_BEDROCK_CONFIG_UNSIGNED,
                    ),
                    self,
                )
            credentials = self.session.get_credentials()
            if credentials is None:
                raise ValueError(
                    "boto3 session has no credentials. Check your AWS configuration "
                    "(environment variables, config files, IAM role, etc.)."
                )
            frozen = credentials.get_frozen_credentials()
            async_session = aioboto3.Session(
                aws_access_key_id=frozen.access_key,
                aws_secret_access_key=frozen.secret_key,
                aws_session_token=frozen.token,
                region_name=self.aws_region or self.session.region_name,
            )
            return _ClientContext(
                async_session.client(
                    "bedrock-runtime",
                    endpoint_url=self.endpoint_url,
                    config=_BEDROCK_CONFIG,
                ),
                self,
            )

        if self.async_session is None:
            self.aws_access_key_id = self.aws_access_key_id or getenv(
                "AWS_ACCESS_KEY_ID"
            )
            self.aws_secret_access_key = self.aws_secret_access_key or getenv(
                "AWS_SECRET_ACCESS_KEY"
            )
            self.aws_session_token = self.aws_session_token or getenv(
                "AWS_SESSION_TOKEN"
            )
            self.aws_region = self.aws_region or getenv("AWS_REGION")

            self.async_session = aioboto3.Session()

        client_kwargs: Dict[str, Any] = {
            "service_name": "bedrock-runtime",
            "region_name": self.aws_region,
            "endpoint_url": self.endpoint_url,
            "config": (
                _BEDROCK_CONFIG_UNSIGNED if self.aws_bearer_token else _BEDROCK_CONFIG
            ),
        }

        if self.aws_bearer_token or self.aws_sso_auth:
            pass
        else:
            if not self.aws_access_key_id or not self.aws_secret_access_key:
                import os

                env_access_key = os.environ.get("AWS_ACCESS_KEY_ID")
                env_secret_key = os.environ.get("AWS_SECRET_ACCESS_KEY")
                env_session_token = os.environ.get("AWS_SESSION_TOKEN")
                env_region = os.environ.get("AWS_REGION")

                if env_access_key and env_secret_key:
                    self.aws_access_key_id = env_access_key
                    self.aws_secret_access_key = env_secret_key
                    self.aws_session_token = env_session_token
                    if env_region:
                        self.aws_region = env_region
                        client_kwargs["region_name"] = self.aws_region

            if self.aws_access_key_id and self.aws_secret_access_key:
                client_kwargs["aws_access_key_id"] = self.aws_access_key_id
                client_kwargs["aws_secret_access_key"] = self.aws_secret_access_key
                if self.aws_session_token:
                    client_kwargs["aws_session_token"] = self.aws_session_token

        return _ClientContext(self.async_session.client(**client_kwargs), self)

    def _supports_cache(self) -> bool:
        model_id = (self.id or "").lower()
        return any(name in model_id for name in _CACHE_SUPPORTED_MODELS)

    def _supports_tool_cache(self) -> bool:
        model_id = (self.id or "").lower()
        return any(name in model_id for name in _TOOL_CACHE_SUPPORTED_MODELS)

    def _format_messages(
        self, messages: List[Message], compress_tool_results: bool = False
    ) -> Tuple[List[Dict[str, Any]], Optional[List[Dict[str, Any]]]]:
        formatted_messages, system_message = super()._format_messages(
            messages, compress_tool_results=compress_tool_results
        )
        # Strip empty text blocks before they reach Bedrock - see
        # _sanitize_empty_text_blocks for the ValidationException it prevents.
        for formatted in formatted_messages:
            _sanitize_empty_text_blocks(formatted.get("content"))
        _sanitize_empty_text_blocks(system_message)
        if system_message and self._supports_cache():
            # Interior breakpoint first: it survives a changing per-request tail,
            # where the trailing one only holds across a single arun's tool calls.
            system_message = _split_system_blocks(
                list(system_message), resolve_volatile(self.xp_volatile_system)
            )
            # Cache everything up to and including the system block.
            system_message = system_message + [_CACHE_POINT]
        # Stash only - agno formats messages BEFORE tools, so emitting here would
        # always report zero tools and the fingerprint dedup would pin that first
        # wrong line for the whole run.
        self._xp_wire_system = "".join(
            b.get("text", "")
            for b in (system_message or [])
            if isinstance(b, dict) and "text" in b
        )
        if formatted_messages and self._supports_cache():
            # Rolling breakpoint on the last message caches the growing conversation
            # prefix too (system + tools are covered above); Bedrock reads the longest
            # previously-cached prefix, so each turn reads the prior turn's write.
            last_content = formatted_messages[-1].get("content")
            if isinstance(last_content, list):
                last_content.append(dict(_CACHE_POINT))
        return formatted_messages, system_message

    def _format_tools_for_request(
        self, tools: Optional[List[Dict[str, Any]]]
    ) -> List[Dict[str, Any]]:
        parsed_tools = super()._format_tools_for_request(tools)
        # Emit here, not in _format_messages: this runs second, so it is the first
        # point that holds both halves of what the provider is actually billed for.
        log_wire_budget(
            provider="bedrock",
            system_text=getattr(self, "_xp_wire_system", "") or "",
            tools=parsed_tools,
        )
        if parsed_tools and self._supports_tool_cache():
            # Cache the (static) tool definitions too.
            parsed_tools = list(parsed_tools) + [_CACHE_POINT]
        return parsed_tools
