from __future__ import annotations

from ..config import Environment
from ..models.generated.communications import (
    CommunicationsStateResponse,
    ConversationRequest,
    ConversationResponse,
    GroupRequest,
    GroupResponse,
    InviteRequest,
    InviteResponse,
    ListConversationsResponse,
    ListGroupsResponse,
    ListInvitesResponse,
    ListMessagesResponse,
    ListPresenceResponse,
    MessageRequest,
    MessageResponse,
    PresenceRequest,
    PresenceResponse,
    UnreadCountResponse,
)
from .base import TypedClient


class CommunicationsClient(TypedClient):
    def __init__(
        self,
        environment: Environment,
        access_token: str | None = None,
        timeout: float = 30.0,
        *,
        base_url_override: str | None = None,
    ):
        super().__init__(environment, "patient", access_token, timeout, base_url_override=base_url_override)

    def state(self) -> CommunicationsStateResponse:
        return self.model(CommunicationsStateResponse, self.get("/communications/state"))

    def list_presence(self) -> ListPresenceResponse:
        return self.model(ListPresenceResponse, self.get("/communications/presence"))

    def upsert_presence(self, request: PresenceRequest) -> PresenceResponse:
        return self.model(PresenceResponse, self.post("/communications/presence", json=request.to_dict()))

    def list_groups(self) -> ListGroupsResponse:
        return self.model(ListGroupsResponse, self.get("/communications/groups"))

    def upsert_group(self, request: GroupRequest) -> GroupResponse:
        return self.model(GroupResponse, self.post("/communications/groups", json=request.to_dict()))

    def list_conversations(self) -> ListConversationsResponse:
        return self.model(ListConversationsResponse, self.get("/communications/conversations"))

    def get_conversations_by_participant(self, participant_id: str) -> ListConversationsResponse:
        return self.model(
            ListConversationsResponse,
            self.get(
                "/communications/conversations/by-participant",
                params={"participantId": participant_id},
            ),
        )

    def get_unread_count(self, participant_id: str) -> UnreadCountResponse:
        return self.model(
            UnreadCountResponse,
            self.get(
                "/communications/conversations/unread-count",
                params={"participantId": participant_id},
            ),
        )

    def upsert_conversation(self, request: ConversationRequest) -> ConversationResponse:
        return self.model(ConversationResponse, self.post("/communications/conversations", json=request.to_dict()))

    def list_messages(self, conversation_id: str | None = None) -> ListMessagesResponse:
        return self.model(
            ListMessagesResponse,
            self.get(
                "/communications/messages", params={"conversation_id": conversation_id} if conversation_id else None
            ),
        )

    def upsert_message(self, request: MessageRequest) -> MessageResponse:
        return self.model(MessageResponse, self.post("/communications/messages", json=request.to_dict()))

    def list_invites(self) -> ListInvitesResponse:
        return self.model(ListInvitesResponse, self.get("/communications/invites"))

    def upsert_invite(self, request: InviteRequest) -> InviteResponse:
        return self.model(InviteResponse, self.post("/communications/invites", json=request.to_dict()))
