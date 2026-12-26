from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ask_connector_assistant_response_200_proposals_item import (
        AskConnectorAssistantResponse200ProposalsItem,
    )


T = TypeVar("T", bound="AskConnectorAssistantResponse200")


@_attrs_define
class AskConnectorAssistantResponse200:
    """
    Attributes:
        conversation_id (UUID):
        answer (str):
        needs_human (bool): True when a person should take it further (open a support ticket).
        proposals (list[AskConnectorAssistantResponse200ProposalsItem]):
    """

    conversation_id: UUID
    answer: str
    needs_human: bool
    proposals: list[AskConnectorAssistantResponse200ProposalsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        conversation_id = str(self.conversation_id)

        answer = self.answer

        needs_human = self.needs_human

        proposals = []
        for proposals_item_data in self.proposals:
            proposals_item = proposals_item_data.to_dict()
            proposals.append(proposals_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "conversation_id": conversation_id,
                "answer": answer,
                "needs_human": needs_human,
                "proposals": proposals,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ask_connector_assistant_response_200_proposals_item import (
            AskConnectorAssistantResponse200ProposalsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        conversation_id = UUID(d.pop("conversation_id"))

        answer = d.pop("answer")

        needs_human = d.pop("needs_human")

        proposals = []
        _proposals = d.pop("proposals")
        for proposals_item_data in _proposals:
            proposals_item = AskConnectorAssistantResponse200ProposalsItem.from_dict(proposals_item_data)

            proposals.append(proposals_item)

        ask_connector_assistant_response_200 = cls(
            conversation_id=conversation_id,
            answer=answer,
            needs_human=needs_human,
            proposals=proposals,
        )

        ask_connector_assistant_response_200.additional_properties = d
        return ask_connector_assistant_response_200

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
