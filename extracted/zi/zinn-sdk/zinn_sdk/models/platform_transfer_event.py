from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformTransferEvent")


@_attrs_define
class PlatformTransferEvent:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        at (datetime.datetime):
        to_status (str):
        actor (str | Unset):
        from_status (str | Unset):
        note (str | Unset):
    """

    id: UUID
    at: datetime.datetime
    to_status: str
    actor: str | Unset = UNSET
    from_status: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        at = self.at.isoformat()

        to_status = self.to_status

        actor = self.actor

        from_status = self.from_status

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "at": at,
                "to_status": to_status,
            }
        )
        if actor is not UNSET:
            field_dict["actor"] = actor
        if from_status is not UNSET:
            field_dict["from_status"] = from_status
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        to_status = d.pop("to_status")

        actor = d.pop("actor", UNSET)

        from_status = d.pop("from_status", UNSET)

        note = d.pop("note", UNSET)

        platform_transfer_event = cls(
            id=id,
            at=at,
            to_status=to_status,
            actor=actor,
            from_status=from_status,
            note=note,
        )

        platform_transfer_event.additional_properties = d
        return platform_transfer_event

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
