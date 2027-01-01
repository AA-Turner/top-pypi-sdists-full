from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    OpenAIBuildResponseCreatePayloadRequest,
    OpenAIChatJsonRequest,
    OpenAIChatRequest,
    OpenAICreateAssistantRequest,
    OpenAIDeleteAssistantRequest,
    OpenAIEmbedRequest,
    OpenAIGetAssistantRequest,
    OpenAIModerateRequest,
    OpenAIUpdateAssistantRequest,
)
from .models import (
    OpenAIBuildResponseCreatePayloadResponse,
    OpenAIChatJsonResponse,
    OpenAIChatResponse,
    OpenAICreateAssistantResponse,
    OpenAIDeleteAssistantResponse,
    OpenAIEmbedResponse,
    OpenAIGetAssistantResponse,
    OpenAIModerateResponse,
    OpenAIUpdateAssistantResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "openai"


class OpenAIClient(ConnectorClient):
    """SDK client for the Openai connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("openai", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def chat(self, request: OpenAIChatRequest) -> OpenAIChatResponse:
        messages = request.messages
        model = request.model
        temperature = request.temperature
        max_tokens = request.max_tokens
        system = request.system
        body = self._merge(
            self._creds,
            {
                "messages": messages,
                "model": model,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "system": system,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "chat"), body)
        return OpenAIChatResponse.from_dict(raw)

    def chat_json(self, request: OpenAIChatJsonRequest) -> OpenAIChatJsonResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "chat-json"), body)
        return OpenAIChatJsonResponse.from_dict(raw)

    def embed(self, request: OpenAIEmbedRequest) -> OpenAIEmbedResponse:
        text = request.text
        model = request.model
        body = self._merge(self._creds, {"text": text, "model": model})
        raw = self._post_raw(self._make_path(_SLUG, "embed"), body)
        return OpenAIEmbedResponse.from_dict(raw)

    def moderate(self, request: OpenAIModerateRequest) -> OpenAIModerateResponse:
        text = request.text
        body = self._merge(self._creds, {"text": text})
        raw = self._post_raw(self._make_path(_SLUG, "moderate"), body)
        return OpenAIModerateResponse.from_dict(raw)

    def build_response_create_payload(
        self, request: OpenAIBuildResponseCreatePayloadRequest
    ) -> OpenAIBuildResponseCreatePayloadResponse:
        model = request.model
        instructions = request.instructions
        user_input = request.user_input
        tools = request.tools
        max_output_tokens = request.max_output_tokens
        temperature = request.temperature
        body = self._merge(
            self._creds,
            {
                "model": model,
                "instructions": instructions,
                "user_input": user_input,
                "tools": tools,
                "max_output_tokens": max_output_tokens,
                "temperature": temperature,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "build-response-create-payload"), body)
        return OpenAIBuildResponseCreatePayloadResponse.from_dict(raw)

    def create_assistant(self, request: OpenAICreateAssistantRequest) -> OpenAICreateAssistantResponse:
        name = request.name
        model = request.model
        instructions = request.instructions
        description = request.description
        tool_types = request.tool_types
        vector_store_ids = request.vector_store_ids
        system_tools = request.system_tools
        mcp_servers = request.mcp_servers
        body = self._merge(
            self._creds,
            {
                "name": name,
                "model": model,
                "instructions": instructions,
                "description": description,
                "tool_types": tool_types,
                "vector_store_ids": vector_store_ids,
                "system_tools": system_tools,
                "mcp_servers": mcp_servers,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "create-assistant"), body)
        return OpenAICreateAssistantResponse.from_dict(raw)

    def update_assistant(self, request: OpenAIUpdateAssistantRequest) -> OpenAIUpdateAssistantResponse:
        assistant_id = request.assistant_id
        name = request.name
        model = request.model
        instructions = request.instructions
        description = request.description
        tool_types = request.tool_types
        vector_store_ids = request.vector_store_ids
        system_tools = request.system_tools
        mcp_servers = request.mcp_servers
        body = self._merge(
            self._creds,
            {
                "assistant_id": assistant_id,
                "name": name,
                "model": model,
                "instructions": instructions,
                "description": description,
                "tool_types": tool_types,
                "vector_store_ids": vector_store_ids,
                "system_tools": system_tools,
                "mcp_servers": mcp_servers,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "update-assistant"), body)
        return OpenAIUpdateAssistantResponse.from_dict(raw)

    def delete_assistant(self, request: OpenAIDeleteAssistantRequest) -> OpenAIDeleteAssistantResponse:
        assistant_id = request.assistant_id
        body = self._merge(self._creds, {"assistant_id": assistant_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-assistant"), body)
        return OpenAIDeleteAssistantResponse.from_dict(raw)

    def get_assistant(self, request: OpenAIGetAssistantRequest) -> OpenAIGetAssistantResponse:
        assistant_id = request.assistant_id
        name = request.name
        model = request.model
        instructions = request.instructions
        description = request.description
        system_tools = request.system_tools
        mcp_servers = request.mcp_servers
        body = self._merge(
            self._creds,
            {
                "assistant_id": assistant_id,
                "name": name,
                "model": model,
                "instructions": instructions,
                "description": description,
                "system_tools": system_tools,
                "mcp_servers": mcp_servers,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "get-assistant"), body)
        return OpenAIGetAssistantResponse.from_dict(raw)
