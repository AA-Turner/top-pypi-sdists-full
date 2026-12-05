from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.leads_dispute_create_body_reason import LeadsDisputeCreateBodyReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="LeadsDisputeCreateBody")


@_attrs_define
class LeadsDisputeCreateBody:
    """
    Attributes:
        item_id (UUID):
        reason (LeadsDisputeCreateBodyReason):
        note (str | Unset):
    """

    item_id: UUID
    reason: LeadsDisputeCreateBodyReason
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        item_id = str(self.item_id)

        reason = self.reason.value

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "item_id": item_id,
                "reason": reason,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        item_id = UUID(d.pop("item_id"))

        reason = LeadsDisputeCreateBodyReason(d.pop("reason"))

        note = d.pop("note", UNSET)

        leads_dispute_create_body = cls(
            item_id=item_id,
            reason=reason,
            note=note,
        )

        leads_dispute_create_body.additional_properties = d
        return leads_dispute_create_body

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
