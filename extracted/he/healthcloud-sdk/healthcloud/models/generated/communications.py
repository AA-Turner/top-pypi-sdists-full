from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Literal, Optional

from ...enums import ConversationKind, GroupKind, InviteChannel, MessageKind, PresenceStatus
from ..base import ApiModel


InviteStatus = Literal["draft", "queued", "sent", "accepted", "expired"]


@dataclass
class PresenceRequest(ApiModel):
    contact_id: str
    presence: PresenceStatus
    last_active_at: Optional[str] = None


@dataclass
class PresenceResponse(ApiModel):
    id: str
    contact_id: str
    presence: PresenceStatus
    last_active_at: str


@dataclass
class ListPresenceResponse(ApiModel):
    presence: list[PresenceResponse]
    total: int


@dataclass
class GroupRequest(ApiModel):
    id: str
    name: str
    group_kind: GroupKind
    member_ids: list[str]
    description: Optional[str] = None
    created_by: Optional[str] = None
    call_enabled: Optional[bool] = None


@dataclass
class GroupResponse(GroupRequest):
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class ListGroupsResponse(ApiModel):
    groups: list[GroupResponse]
    total: int


@dataclass
class ConversationRequest(ApiModel):
    id: str
    kind: ConversationKind
    participant_ids: Optional[List[str]] = None
    group_id: Optional[str] = None
    title: Optional[str] = None
    last_message_preview: Optional[str] = None
    unread_count: Optional[int] = None


@dataclass
class ConversationResponse(ConversationRequest):
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


@dataclass
class ListConversationsResponse(ApiModel):
    conversations: list[ConversationResponse]
    total: int


@dataclass
class MessageRequest(ApiModel):
    id: str
    conversation_id: str
    sender_id: str
    kind: MessageKind
    body: str


@dataclass
class MessageResponse(MessageRequest):
    status: Literal["sent"] = "sent"
    created_at: Optional[str] = None


@dataclass
class ListMessagesResponse(ApiModel):
    messages: list[MessageResponse]
    total: int


@dataclass
class InviteRequest(ApiModel):
    id: str
    name: str
    destination: str
    channel: InviteChannel
    role: Optional[str] = None


@dataclass
class InviteResponse(InviteRequest):
    status: Optional[InviteStatus] = None
    invite_code: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class ListInvitesResponse(ApiModel):
    invites: list[InviteResponse]
    total: int


@dataclass
class CommunicationsStateResponse(ApiModel):
    presence: list[PresenceResponse] = field(default_factory=list)
    groups: list[GroupResponse] = field(default_factory=list)
    conversations: list[ConversationResponse] = field(default_factory=list)
    messages: list[MessageResponse] = field(default_factory=list)
    invites: list[InviteResponse] = field(default_factory=list)


@dataclass
class UnreadCountResponse(ApiModel):
    participant_id: Optional[str] = None
    total_unread: Optional[int] = None
