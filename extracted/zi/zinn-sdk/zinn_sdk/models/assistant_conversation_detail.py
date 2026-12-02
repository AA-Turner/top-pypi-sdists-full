from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.agent_proposal import AgentProposal
    from ..models.assistant_message import AssistantMessage


T = TypeVar("T", bound="AssistantConversationDetail")


@_attrs_define
class AssistantConversationDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        title (str): The first question, truncated, so a list of threads is readable.
        escalated_ticket_id (None | UUID): Set once this thread became a support ticket.
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        messages (list[AssistantMessage]):
        proposals (list[AgentProposal]): Actions the assistant suggested in this thread. **Nothing here has happened** —
            a proposal is a suggestion with a confirm button, and it is applied only by `POST
            /v1/ai/proposals/{proposalId}/decision`, which re-checks that you hold the action's own permission in that
            organization at the moment you press it.

            ⭐ The same `AgentProposal` shape `GET /v1/ai/proposals` returns, deliberately: one row, one public shape, one
            decision endpoint.
    """

    id: UUID
    title: str
    escalated_ticket_id: None | UUID
    created_at: datetime.datetime
    updated_at: datetime.datetime
    messages: list[AssistantMessage]
    proposals: list[AgentProposal]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        escalated_ticket_id: None | str
        if isinstance(self.escalated_ticket_id, UUID):
            escalated_ticket_id = str(self.escalated_ticket_id)
        else:
            escalated_ticket_id = self.escalated_ticket_id

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        messages = []
        for messages_item_data in self.messages:
            messages_item = messages_item_data.to_dict()
            messages.append(messages_item)

        proposals = []
        for proposals_item_data in self.proposals:
            proposals_item = proposals_item_data.to_dict()
            proposals.append(proposals_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "escalated_ticket_id": escalated_ticket_id,
                "created_at": created_at,
                "updated_at": updated_at,
                "messages": messages,
                "proposals": proposals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agent_proposal import AgentProposal  # noqa: PLC0415
        from ..models.assistant_message import AssistantMessage  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        def _parse_escalated_ticket_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                escalated_ticket_id_type_1 = UUID(data)

                return escalated_ticket_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        escalated_ticket_id = _parse_escalated_ticket_id(d.pop("escalated_ticket_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        messages = []
        _messages = d.pop("messages")
        for messages_item_data in _messages:
            messages_item = AssistantMessage.from_dict(messages_item_data)

            messages.append(messages_item)

        proposals = []
        _proposals = d.pop("proposals")
        for proposals_item_data in _proposals:
            proposals_item = AgentProposal.from_dict(proposals_item_data)

            proposals.append(proposals_item)

        assistant_conversation_detail = cls(
            id=id,
            title=title,
            escalated_ticket_id=escalated_ticket_id,
            created_at=created_at,
            updated_at=updated_at,
            messages=messages,
            proposals=proposals,
        )

        assistant_conversation_detail.additional_properties = d
        return assistant_conversation_detail

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
