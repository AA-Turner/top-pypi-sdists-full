from __future__ import annotations

import json
import math
import re
from ipaddress import IPv4Address
from dataclasses import asdict, dataclass, field
from typing import Any, Mapping, Optional
from urllib.parse import urlparse, urlsplit

from model_proxy.types.protocol import LLMCallProtocol
from model_proxy.types.artifacts import ArtifactsConfig
from model_proxy.types.message_policy import MessagePolicy
from model_proxy.types.telemetry import LangfuseConfig, new_instance_id, validate_instance_name

PROTECTED_BODY_FIELDS = {
    "model", "messages", "input", "system", "tools", "tool_choice", "stream", "stream_options",
    "max_tokens", "max_completion_tokens", "max_output_tokens", "temperature", "top_p", "reasoning_effort",
    "session_id", "turn_id", "version", "expected_version", "model_version", "message_policy",
}
HOP_HEADERS = {"connection", "proxy-connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
               "te", "trailer", "transfer-encoding", "upgrade"}
# Business headers, credentials and cookies are caller-controlled. Reserve only
# transport fields that must describe the proxy's actual upstream connection/body.
PROTECTED_HEADERS = HOP_HEADERS | {
    "host", "content-length", "content-type", "content-encoding", "accept-encoding",
}


def validate_header(name: str, value: str) -> None:
    """Validate the wire representation shared by configuration and trusted hooks."""
    if not isinstance(name, str) or not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name):
        raise ValueError("Invalid configured header name.")
    if (not isinstance(value, str) or value != value.strip(" \t")
            or any(ord(char) < 32 and char != "\t" or ord(char) >= 127 for char in value)):
        raise ValueError("Invalid configured header value; headers must be ASCII without control characters.")


def _display_upstream_url(url: str) -> str:
    """Hide fixed query credentials in ordinary audit and instance displays."""
    return urlsplit(url)._replace(query="", fragment="").geturl()


def _validate_responses_extensions(protocol: LLMCallProtocol, extra_body: Mapping[str, Any],
                                   *, allow_store: bool = False) -> None:
    store = extra_body.get("store", False)
    if protocol is LLMCallProtocol.OPENAI_RESPONSES and (
        (store is not False and not (allow_store and store is True)) or {
            "previous_response_id", "conversation", "background", "reasoning", "text", "instructions",
            "parallel_tool_calls", "truncation", "context_management", "prompt", "include",
            "thinking", "output_config", "response_format", "n",
        }.intersection(extra_body)
    ):
        raise ValueError("model proxy Responses extra_body contains state or semantic fields")


@dataclass(frozen=True)
class GenerationConfig:
    temperature: Optional[float] = None
    top_p: Optional[float] = None
    reasoning_effort: Optional[str] = None
    max_completion_tokens: Optional[int] = None


@dataclass(frozen=True)
class ModelProxyProviderConfig:
    """Upstream settings shared by the CLI and scoped Python entry point."""

    url: str
    protocol: LLMCallProtocol
    api_key: Optional[str] = field(default=None, repr=False)
    headers: Mapping[str, str] = field(default_factory=dict)
    max_steps: Optional[int] = None
    request_timeout_seconds: float = 600
    generation: GenerationConfig = field(default_factory=GenerationConfig)
    extra_body: Mapping[str, Any] = field(default_factory=dict)
    drop_params: tuple[str, ...] = ()
    response_preparation_timeout_seconds: float = 600
    attempts: int = 3
    total_timeout_seconds: Optional[float] = 600
    message_policy: MessagePolicy = field(default_factory=MessagePolicy)

    @classmethod
    def from_url(
        cls,
        *,
        url: str,
        api_key: Optional[str] = None,
        headers: Optional[Mapping[str, str]] = None,
        max_steps: Optional[int] = None,
        request_timeout_seconds: float = 600,
        response_preparation_timeout_seconds: float = 600,
        generation: Optional[GenerationConfig] = None,
        extra_body: Optional[Mapping[str, Any]] = None,
        drop_params: tuple[str, ...] = (),
        attempts: int = 3,
        total_timeout_seconds: Optional[float] = 600,
        message_policy: MessagePolicy | None = None,
    ) -> "ModelProxyProviderConfig":
        """Build upstream settings and infer their protocol from the URL."""

        return cls(
            url=url,
            protocol=LLMCallProtocol.from_url(url),
            api_key=api_key,
            headers=headers if headers is not None else {},
            max_steps=max_steps,
            request_timeout_seconds=request_timeout_seconds,
            response_preparation_timeout_seconds=response_preparation_timeout_seconds,
            generation=generation if generation is not None else GenerationConfig(),
            extra_body=extra_body if extra_body is not None else {},
            drop_params=drop_params,
            attempts=attempts,
            total_timeout_seconds=total_timeout_seconds,
            message_policy=message_policy if message_policy is not None else MessagePolicy(),
        )

    def validate(self) -> None:
        if not isinstance(self.protocol, LLMCallProtocol):
            raise ValueError("model proxy provider protocol is invalid")
        self._validate_chat_options()
        if self.generation.max_completion_tokens is not None and (
            type(self.generation.max_completion_tokens) is not int or self.generation.max_completion_tokens <= 0
        ):
            raise ValueError("model proxy generation.max_completion_tokens must be a positive integer or null")
        try:
            json.dumps({"generation": asdict(self.generation), "extra_body": dict(self.extra_body)}, allow_nan=False)
        except (ValueError, TypeError) as exc:
            raise ValueError("model proxy generation and extra_body must contain finite JSON values") from exc
        parsed = urlparse(self.url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("model proxy provider.url must be an absolute HTTP(S) URL")
        if parsed.username or parsed.password or parsed.fragment or any(c in self.url for c in "\r\n"):
            raise ValueError("model proxy provider.url must not contain credentials or fragment")
        try:
            _ = parsed.port
        except ValueError as exc:
            raise ValueError("model proxy provider.url has an invalid port") from exc
        if self.api_key is not None:
            if not isinstance(self.api_key, str) or not self.api_key:
                raise ValueError("model proxy provider api_key is invalid")
            validate_header("authorization", "Bearer " + self.api_key)
        if PROTECTED_BODY_FIELDS.intersection(self.extra_body):
            raise ValueError("model proxy extra_body contains protected fields")
        self._validate_drop_params()
        for name, value in self.headers.items():
            validate_header(name, value)
            if name.lower() in PROTECTED_HEADERS:
                raise ValueError("model proxy provider headers contain protected headers")
        if self.max_steps is not None and self.max_steps <= 0:
            raise ValueError("model proxy max_steps must be greater than 0")
        self._validate_execution()

    def _validate_chat_options(self):
        if not isinstance(self.message_policy, MessagePolicy):
            raise ValueError("model proxy message_policy must be a MessagePolicy")
        if self.message_policy.active and self.protocol != LLMCallProtocol.OPENAI_CHAT_COMPLETIONS:
            raise ValueError("Non-identity message_policy requires a Chat Completions upstream")

    def _validate_drop_params(self):
        if not isinstance(self.drop_params, (tuple, list)) or any(
            not isinstance(path, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*", path)
            for path in self.drop_params
        ):
            raise ValueError("drop_params must be a list of dot-separated object field paths")
        if any(path.split('.')[0] in {"model", "messages", "input", "system", "tools", "stream",
                                      "session_id", "turn_id", "version"} for path in self.drop_params):
            raise ValueError("drop_params cannot remove model input, transport or identity fields")

    def _validate_execution(self) -> None:
        if not math.isfinite(self.request_timeout_seconds) or self.request_timeout_seconds <= 0:
            raise ValueError("model proxy request_timeout_seconds must be a finite positive number")
        if (not math.isfinite(self.response_preparation_timeout_seconds)
                or self.response_preparation_timeout_seconds <= 0):
            raise ValueError("model proxy response_preparation_timeout_seconds must be a finite positive number")
        if type(self.attempts) is not int or self.attempts < 1:
            raise ValueError("model proxy attempts must be a positive integer")
        if self.total_timeout_seconds is not None and (
            not math.isfinite(self.total_timeout_seconds) or self.total_timeout_seconds <= 0
        ):
            raise ValueError("model proxy total_timeout_seconds must be a finite positive number")


@dataclass(frozen=True)
class ModelProxyConfig:
    """Shared runtime configuration; scoped adds the embedded control layer."""

    session_id: str
    provider: ModelProxyProviderConfig
    metadata: Mapping[str, Any] = field(default_factory=dict)
    port: int = 0
    health_check_interval_seconds: float = 0.2
    scoped: bool = True
    client_protocol: Optional[LLMCallProtocol] = None
    langfuse: LangfuseConfig | None = None
    instance_name: str = "proxy"
    instance_id: str = ""
    host: str = "127.0.0.1"
    artifacts: ArtifactsConfig | None = None

    def __post_init__(self) -> None:
        if not self.instance_id:
            object.__setattr__(self, "instance_id", new_instance_id(self.instance_name))

    def validate(self) -> None:
        self.provider.validate()
        session = self.metadata.get("observation_session_id")
        if session is not None and (not isinstance(session, str) or not session
                                    or not session.isascii() or len(session) >= 200):
            raise ValueError("observation_session_id must be a nonempty ASCII string shorter than 200 characters")
        if "display_name" in self.metadata and not isinstance(self.metadata["display_name"], str):
            raise ValueError("display_name must be a string")
        if self.artifacts is not None:
            self.artifacts.validate()
        try:
            if not isinstance(self.host, str):
                raise ValueError
            IPv4Address(self.host)
        except ValueError as exc:
            raise ValueError("Model Proxy host must be an IPv4 address.") from exc
        validate_instance_name(self.instance_name)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", self.instance_id):
            raise ValueError("Invalid Model Proxy instance ID.")
        if self.langfuse is not None:
            self.langfuse.validate()
            if self.artifacts is None:
                raise ValueError("Langfuse requires artifacts.root for durable export")
        if type(self.scoped) is not bool:
            raise ValueError("scoped must be a boolean")
        if self.client_protocol is not None and not isinstance(self.client_protocol, LLMCallProtocol):
            raise ValueError("client_protocol is invalid")
        if not 0 <= self.port <= 65535:
            raise ValueError("Model Proxy port must be between 0 and 65535")
        if not math.isfinite(self.health_check_interval_seconds) or self.health_check_interval_seconds <= 0:
            raise ValueError("health check interval must be a finite positive number")
