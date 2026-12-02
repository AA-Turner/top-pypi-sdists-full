from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_event_subscription_write_card_visibility import BoardEventSubscriptionWriteCardVisibility
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardEventSubscriptionWrite")


@_attrs_define
class BoardEventSubscriptionWrite:
    """
    Attributes:
        event_type (str):
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        label_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_visibility (BoardEventSubscriptionWriteCardVisibility | Unset):
        enabled (bool | Unset):
    """

    event_type: str
    column_id: UUID
    label_id: UUID | Unset = UNSET
    card_visibility: BoardEventSubscriptionWriteCardVisibility | Unset = UNSET
    enabled: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event_type = self.event_type

        column_id = str(self.column_id)

        label_id: str | Unset = UNSET
        if not isinstance(self.label_id, Unset):
            label_id = str(self.label_id)

        card_visibility: str | Unset = UNSET
        if not isinstance(self.card_visibility, Unset):
            card_visibility = self.card_visibility.value

        enabled = self.enabled

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "event_type": event_type,
                "column_id": column_id,
            }
        )
        if label_id is not UNSET:
            field_dict["label_id"] = label_id
        if card_visibility is not UNSET:
            field_dict["card_visibility"] = card_visibility
        if enabled is not UNSET:
            field_dict["enabled"] = enabled

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        event_type = d.pop("event_type")

        column_id = UUID(d.pop("column_id"))

        _label_id = d.pop("label_id", UNSET)
        label_id: UUID | Unset
        if isinstance(_label_id, Unset):
            label_id = UNSET
        else:
            label_id = UUID(_label_id)

        _card_visibility = d.pop("card_visibility", UNSET)
        card_visibility: BoardEventSubscriptionWriteCardVisibility | Unset
        if isinstance(_card_visibility, Unset):
            card_visibility = UNSET
        else:
            card_visibility = BoardEventSubscriptionWriteCardVisibility(_card_visibility)

        enabled = d.pop("enabled", UNSET)

        board_event_subscription_write = cls(
            event_type=event_type,
            column_id=column_id,
            label_id=label_id,
            card_visibility=card_visibility,
            enabled=enabled,
        )

        board_event_subscription_write.additional_properties = d
        return board_event_subscription_write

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
