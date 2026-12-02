from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.holder_verification_staff_next_steps_item_kind import HolderVerificationStaffNextStepsItemKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="HolderVerificationStaffNextStepsItem")


@_attrs_define
class HolderVerificationStaffNextStepsItem:
    """
    Attributes:
        kind (HolderVerificationStaffNextStepsItemKind | Unset):
        at (datetime.datetime | Unset):
        days_before (int | Unset):
    """

    kind: HolderVerificationStaffNextStepsItemKind | Unset = UNSET
    at: datetime.datetime | Unset = UNSET
    days_before: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        days_before = self.days_before

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if kind is not UNSET:
            field_dict["kind"] = kind
        if at is not UNSET:
            field_dict["at"] = at
        if days_before is not UNSET:
            field_dict["days_before"] = days_before

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _kind = d.pop("kind", UNSET)
        kind: HolderVerificationStaffNextStepsItemKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = HolderVerificationStaffNextStepsItemKind(_kind)

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        days_before = d.pop("days_before", UNSET)

        holder_verification_staff_next_steps_item = cls(
            kind=kind,
            at=at,
            days_before=days_before,
        )

        holder_verification_staff_next_steps_item.additional_properties = d
        return holder_verification_staff_next_steps_item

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
