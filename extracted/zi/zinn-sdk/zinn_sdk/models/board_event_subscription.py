from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.board_event_subscription_card_visibility import BoardEventSubscriptionCardVisibility
from ..types import UNSET, Unset

T = TypeVar("T", bound="BoardEventSubscription")


@_attrs_define
class BoardEventSubscription:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        event_type (str):
        column_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        enabled (bool):
        label_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_visibility (BoardEventSubscriptionCardVisibility | Unset):
        card_count (int | Unset):
        last_card_at (datetime.datetime | None | Unset):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    board_id: UUID
    event_type: str
    column_id: UUID
    enabled: bool
    label_id: UUID | Unset = UNSET
    card_visibility: BoardEventSubscriptionCardVisibility | Unset = UNSET
    card_count: int | Unset = UNSET
    last_card_at: datetime.datetime | None | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        board_id = str(self.board_id)

        event_type = self.event_type

        column_id = str(self.column_id)

        enabled = self.enabled

        label_id: str | Unset = UNSET
        if not isinstance(self.label_id, Unset):
            label_id = str(self.label_id)

        card_visibility: str | Unset = UNSET
        if not isinstance(self.card_visibility, Unset):
            card_visibility = self.card_visibility.value

        card_count = self.card_count

        last_card_at: None | str | Unset
        if isinstance(self.last_card_at, Unset):
            last_card_at = UNSET
        elif isinstance(self.last_card_at, datetime.datetime):
            last_card_at = self.last_card_at.isoformat()
        else:
            last_card_at = self.last_card_at

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "board_id": board_id,
                "event_type": event_type,
                "column_id": column_id,
                "enabled": enabled,
            }
        )
        if label_id is not UNSET:
            field_dict["label_id"] = label_id
        if card_visibility is not UNSET:
            field_dict["card_visibility"] = card_visibility
        if card_count is not UNSET:
            field_dict["card_count"] = card_count
        if last_card_at is not UNSET:
            field_dict["last_card_at"] = last_card_at
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        board_id = UUID(d.pop("board_id"))

        event_type = d.pop("event_type")

        column_id = UUID(d.pop("column_id"))

        enabled = d.pop("enabled")

        _label_id = d.pop("label_id", UNSET)
        label_id: UUID | Unset
        if isinstance(_label_id, Unset):
            label_id = UNSET
        else:
            label_id = UUID(_label_id)

        _card_visibility = d.pop("card_visibility", UNSET)
        card_visibility: BoardEventSubscriptionCardVisibility | Unset
        if isinstance(_card_visibility, Unset):
            card_visibility = UNSET
        else:
            card_visibility = BoardEventSubscriptionCardVisibility(_card_visibility)

        card_count = d.pop("card_count", UNSET)

        def _parse_last_card_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_card_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_card_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_card_at = _parse_last_card_at(d.pop("last_card_at", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        board_event_subscription = cls(
            id=id,
            board_id=board_id,
            event_type=event_type,
            column_id=column_id,
            enabled=enabled,
            label_id=label_id,
            card_visibility=card_visibility,
            card_count=card_count,
            last_card_at=last_card_at,
            created_at=created_at,
        )

        board_event_subscription.additional_properties = d
        return board_event_subscription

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
