from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminTrialTemplateUpdate")


@_attrs_define
class AdminTrialTemplateUpdate:
    """At least one field is required; an empty body is refused rather than answered 200, which would read to the operator
    as "saved".

        Attributes:
            duration_days (int | Unset):
            is_active (bool | Unset):
    """

    duration_days: int | Unset = UNSET
    is_active: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        duration_days = self.duration_days

        is_active = self.is_active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if duration_days is not UNSET:
            field_dict["duration_days"] = duration_days
        if is_active is not UNSET:
            field_dict["is_active"] = is_active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        duration_days = d.pop("duration_days", UNSET)

        is_active = d.pop("is_active", UNSET)

        admin_trial_template_update = cls(
            duration_days=duration_days,
            is_active=is_active,
        )

        admin_trial_template_update.additional_properties = d
        return admin_trial_template_update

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
