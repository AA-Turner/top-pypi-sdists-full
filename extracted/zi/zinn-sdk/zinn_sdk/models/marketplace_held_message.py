from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_held_message_policy_signals_item import MarketplaceHeldMessagePolicySignalsItem


T = TypeVar("T", bound="MarketplaceHeldMessage")


@_attrs_define
class MarketplaceHeldMessage:
    """
    Attributes:
        id (UUID):
        conversation_id (UUID):
        context (str):
        sender_org_id (UUID):
        created_at (datetime.datetime):
        body (str): The ORIGINAL text, not the masked copy — a reviewer must see what was typed.
        policy_confidence (int | Unset):
        policy_signals (list[MarketplaceHeldMessagePolicySignalsItem] | Unset):
    """

    id: UUID
    conversation_id: UUID
    context: str
    sender_org_id: UUID
    created_at: datetime.datetime
    body: str
    policy_confidence: int | Unset = UNSET
    policy_signals: list[MarketplaceHeldMessagePolicySignalsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        conversation_id = str(self.conversation_id)

        context = self.context

        sender_org_id = str(self.sender_org_id)

        created_at = self.created_at.isoformat()

        body = self.body

        policy_confidence = self.policy_confidence

        policy_signals: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.policy_signals, Unset):
            policy_signals = []
            for policy_signals_item_data in self.policy_signals:
                policy_signals_item = policy_signals_item_data.to_dict()
                policy_signals.append(policy_signals_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "conversation_id": conversation_id,
                "context": context,
                "sender_org_id": sender_org_id,
                "created_at": created_at,
                "body": body,
            }
        )
        if policy_confidence is not UNSET:
            field_dict["policy_confidence"] = policy_confidence
        if policy_signals is not UNSET:
            field_dict["policy_signals"] = policy_signals

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_held_message_policy_signals_item import MarketplaceHeldMessagePolicySignalsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        conversation_id = UUID(d.pop("conversation_id"))

        context = d.pop("context")

        sender_org_id = UUID(d.pop("sender_org_id"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        body = d.pop("body")

        policy_confidence = d.pop("policy_confidence", UNSET)

        _policy_signals = d.pop("policy_signals", UNSET)
        policy_signals: list[MarketplaceHeldMessagePolicySignalsItem] | Unset = UNSET
        if _policy_signals is not UNSET:
            policy_signals = []
            for policy_signals_item_data in _policy_signals:
                policy_signals_item = MarketplaceHeldMessagePolicySignalsItem.from_dict(policy_signals_item_data)

                policy_signals.append(policy_signals_item)

        marketplace_held_message = cls(
            id=id,
            conversation_id=conversation_id,
            context=context,
            sender_org_id=sender_org_id,
            created_at=created_at,
            body=body,
            policy_confidence=policy_confidence,
            policy_signals=policy_signals,
        )

        marketplace_held_message.additional_properties = d
        return marketplace_held_message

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
