"""CLI parsing and shared standalone configuration construction."""

from __future__ import annotations

from pathlib import Path

from model_proxy.types.config import (
    PROTECTED_HEADERS, GenerationConfig, ModelProxyConfig, ModelProxyProviderConfig, validate_header,
)
from model_proxy.types.protocol import LLMCallProtocol
from model_proxy.types.artifacts import ArtifactsConfig
from model_proxy.types.message_policy import MessagePolicy
from model_proxy.types.telemetry import LangfuseConfig


PROTOCOLS = {
    "openai-chat": LLMCallProtocol.OPENAI_CHAT_COMPLETIONS,
    "openai-responses": LLMCallProtocol.OPENAI_RESPONSES,
    "anthropic": LLMCallProtocol.ANTHROPIC_MESSAGES,
}
PATHS = {protocol: protocol.path_suffix for protocol in LLMCallProtocol}


def build_config(packet: dict) -> ModelProxyConfig:
    """Build and validate the same settings in both CLI and daemon."""
    if not isinstance(packet, dict) or not isinstance(packet.get('url'), str):
        raise ValueError('Launch configuration requires an upstream url.')
    protocol = PROTOCOLS[packet['to']] if packet.get('to') else infer_protocol(packet['url'])
    drop_params = packet.get("drop_params", ())
    if not isinstance(drop_params, (list, tuple)):
        raise ValueError("drop_params must be an array of field paths")
    provider = ModelProxyProviderConfig(
        url=packet["url"], protocol=protocol, api_key=packet.get("api_key"),
        headers=packet.get("headers", {}), extra_body=packet.get("body", {}),
        drop_params=tuple(drop_params),
        message_policy=MessagePolicy.from_dict(packet.get("message_policy", {})),
        attempts=packet.get("retry", ModelProxyProviderConfig.attempts),
        generation=GenerationConfig(**packet.get("generation", {})),
        total_timeout_seconds=packet.get("timeout", ModelProxyProviderConfig.total_timeout_seconds),
        request_timeout_seconds=packet.get("read_timeout", ModelProxyProviderConfig.request_timeout_seconds),
        response_preparation_timeout_seconds=packet.get(
            "preparation_timeout", ModelProxyProviderConfig.response_preparation_timeout_seconds))
    config = ModelProxyConfig(
        session_id="", scoped=False, provider=provider, port=packet.get("port", 0),
        host=packet.get("host", ModelProxyConfig.host),
        client_protocol=PROTOCOLS[packet["from"]] if packet.get("from") else None,
        artifacts=ArtifactsConfig(Path(packet["artifacts_root"]), packet.get("model_calls_retain", "errors"), False)
        if packet.get("artifacts_root") else None,
        metadata=packet.get('metadata', {}),
        langfuse=LangfuseConfig(**packet["langfuse"]) if packet.get("langfuse") else None)
    config.validate()
    return config


def infer_protocol(url: str) -> LLMCallProtocol:
    try:
        return LLMCallProtocol.from_url(url)
    except ValueError as exc:
        raise ValueError("Cannot infer upstream protocol. Supply a full model endpoint URL; "
                         "for custom endpoint paths specify --upstream-protocol. No path is appended.") from exc


def parse_headers(values: list[str]) -> dict[str, str]:
    headers = {}
    for value in values:
        name, separator, content = value.partition(":")
        name = name.strip().lower()
        if not separator:
            raise ValueError("Invalid configured header name.")
        content = content.strip()
        validate_header(name, content)
        if name in PROTECTED_HEADERS:
            raise ValueError("Invalid or transport-managed configured header.")
        headers[name] = content
    return headers
