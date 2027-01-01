from __future__ import annotations

from ...models.base import JsonValue
from ..base import ConnectorClient
from .generated_requests import (
    ElevenLabsCreateAgentRequest,
    ElevenLabsCreateToolRequest,
    ElevenLabsDeleteAgentRequest,
    ElevenLabsDeleteToolRequest,
    ElevenLabsDuplicateAgentRequest,
    ElevenLabsGetAgentRequest,
    ElevenLabsGetAllAgentsRequest,
    ElevenLabsGetAllConversationsRequest,
    ElevenLabsGetAllToolsRequest,
    ElevenLabsGetConversationRequest,
    ElevenLabsGetToolDependentAgentsRequest,
    ElevenLabsGetToolRequest,
    ElevenLabsGetVoiceRequest,
    ElevenLabsSynthesizeRequest,
    ElevenLabsUpdateAgentRequest,
    ElevenLabsUpdateToolRequest,
)
from .models import (
    ElevenLabsCreateAgentResponse,
    ElevenLabsCreateToolResponse,
    ElevenLabsDeleteAgentResponse,
    ElevenLabsDeleteToolResponse,
    ElevenLabsDuplicateAgentResponse,
    ElevenLabsGetAgentResponse,
    ElevenLabsGetAllAgentsResponse,
    ElevenLabsGetAllConversationsResponse,
    ElevenLabsGetAllToolsResponse,
    ElevenLabsGetConversationResponse,
    ElevenLabsGetToolDependentAgentsResponse,
    ElevenLabsGetToolResponse,
    ElevenLabsGetUserResponse,
    ElevenLabsGetVoiceResponse,
    ElevenLabsListVoicesResponse,
    ElevenLabsSynthesizeResponse,
    ElevenLabsUpdateAgentResponse,
    ElevenLabsUpdateToolResponse,
)

#: Slug used in every gateway path for this connector.
_SLUG = "elevenlabs"


class ElevenLabsClient(ConnectorClient):
    """SDK client for the Elevenlabs connector."""

    def __init__(
        self,
        gateway_url: str,
        *,
        api_key: str,
        access_token: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        super().__init__(gateway_url, access_token=access_token, timeout=timeout)
        self._require_credentials("elevenlabs", api_key=api_key)
        self._creds: dict[str, JsonValue] = {"api_key": api_key}

    def synthesize(self, request: ElevenLabsSynthesizeRequest) -> ElevenLabsSynthesizeResponse:
        voice_id = request.voice_id
        text = request.text
        model_id = request.model_id
        voice_settings = request.voice_settings
        output_format = request.output_format
        language_code = request.language_code
        seed = request.seed
        body = self._merge(
            self._creds,
            {
                "voice_id": voice_id,
                "text": text,
                "model_id": model_id,
                "voice_settings": voice_settings,
                "output_format": output_format,
                "language_code": language_code,
                "seed": seed,
            },
        )
        raw = self._post_raw(self._make_path(_SLUG, "synthesize"), body)
        return ElevenLabsSynthesizeResponse.from_dict(raw)

    def list_voices(self) -> ElevenLabsListVoicesResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "list-voices"), body)
        return ElevenLabsListVoicesResponse.from_dict(raw)

    def get_voice(self, request: ElevenLabsGetVoiceRequest) -> ElevenLabsGetVoiceResponse:
        voice_id = request.voice_id
        body = self._merge(self._creds, {"voice_id": voice_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-voice"), body)
        return ElevenLabsGetVoiceResponse.from_dict(raw)

    def get_user(self) -> ElevenLabsGetUserResponse:
        body = dict(self._creds)
        raw = self._post_raw(self._make_path(_SLUG, "get-user"), body)
        return ElevenLabsGetUserResponse.from_dict(raw)

    def get_all_agents(self, request: ElevenLabsGetAllAgentsRequest) -> ElevenLabsGetAllAgentsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-all-agents"), body)
        return ElevenLabsGetAllAgentsResponse.from_dict(raw)

    def get_agent(self, request: ElevenLabsGetAgentRequest) -> ElevenLabsGetAgentResponse:
        agent_id = request.agent_id
        body = self._merge(self._creds, {"agent_id": agent_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-agent"), body)
        return ElevenLabsGetAgentResponse.from_dict(raw)

    def create_agent(self, request: ElevenLabsCreateAgentRequest) -> ElevenLabsCreateAgentResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "create-agent"), body)
        return ElevenLabsCreateAgentResponse.from_dict(raw)

    def update_agent(self, request: ElevenLabsUpdateAgentRequest) -> ElevenLabsUpdateAgentResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "update-agent"), body)
        return ElevenLabsUpdateAgentResponse.from_dict(raw)

    def delete_agent(self, request: ElevenLabsDeleteAgentRequest) -> ElevenLabsDeleteAgentResponse:
        agent_id = request.agent_id
        body = self._merge(self._creds, {"agent_id": agent_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-agent"), body)
        return ElevenLabsDeleteAgentResponse.from_dict(raw)

    def duplicate_agent(self, request: ElevenLabsDuplicateAgentRequest) -> ElevenLabsDuplicateAgentResponse:
        agent_id = request.agent_id
        name = request.name
        body = self._merge(self._creds, {"agent_id": agent_id, "name": name})
        raw = self._post_raw(self._make_path(_SLUG, "duplicate-agent"), body)
        return ElevenLabsDuplicateAgentResponse.from_dict(raw)

    def get_all_tools(self, request: ElevenLabsGetAllToolsRequest) -> ElevenLabsGetAllToolsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-all-tools"), body)
        return ElevenLabsGetAllToolsResponse.from_dict(raw)

    def get_tool(self, request: ElevenLabsGetToolRequest) -> ElevenLabsGetToolResponse:
        tool_id = request.tool_id
        body = self._merge(self._creds, {"tool_id": tool_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-tool"), body)
        return ElevenLabsGetToolResponse.from_dict(raw)

    def get_tool_dependent_agents(
        self, request: ElevenLabsGetToolDependentAgentsRequest
    ) -> ElevenLabsGetToolDependentAgentsResponse:
        tool_id = request.tool_id
        body = self._merge(self._creds, {"tool_id": tool_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-tool-dependent-agents"), body)
        return ElevenLabsGetToolDependentAgentsResponse.from_dict(raw)

    def create_tool(self, request: ElevenLabsCreateToolRequest) -> ElevenLabsCreateToolResponse:
        tool_config = request.tool_config
        body = self._merge(self._creds, {"tool_config": tool_config})
        raw = self._post_raw(self._make_path(_SLUG, "create-tool"), body)
        return ElevenLabsCreateToolResponse.from_dict(raw)

    def update_tool(self, request: ElevenLabsUpdateToolRequest) -> ElevenLabsUpdateToolResponse:
        tool_id = request.tool_id
        tool_config = request.tool_config
        body = self._merge(self._creds, {"tool_id": tool_id, "tool_config": tool_config})
        raw = self._post_raw(self._make_path(_SLUG, "update-tool"), body)
        return ElevenLabsUpdateToolResponse.from_dict(raw)

    def delete_tool(self, request: ElevenLabsDeleteToolRequest) -> ElevenLabsDeleteToolResponse:
        tool_id = request.tool_id
        body = self._merge(self._creds, {"tool_id": tool_id})
        raw = self._post_raw(self._make_path(_SLUG, "delete-tool"), body)
        return ElevenLabsDeleteToolResponse.from_dict(raw)

    def get_all_conversations(
        self, request: ElevenLabsGetAllConversationsRequest
    ) -> ElevenLabsGetAllConversationsResponse:
        request = request.request
        body = self._merge_request(self._creds, request)
        raw = self._post_raw(self._make_path(_SLUG, "get-all-conversations"), body)
        return ElevenLabsGetAllConversationsResponse.from_dict(raw)

    def get_conversation(self, request: ElevenLabsGetConversationRequest) -> ElevenLabsGetConversationResponse:
        conversation_id = request.conversation_id
        body = self._merge(self._creds, {"conversation_id": conversation_id})
        raw = self._post_raw(self._make_path(_SLUG, "get-conversation"), body)
        return ElevenLabsGetConversationResponse.from_dict(raw)
