from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteTwoStepUpdate")


@_attrs_define
class SiteTwoStepUpdate:
    """
    Attributes:
        enabled (bool):
        admins_required (bool | Unset): Every administrator must set it up before using wp-admin. Default: False.
    """

    enabled: bool
    admins_required: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        admins_required = self.admins_required

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if admins_required is not UNSET:
            field_dict["admins_required"] = admins_required

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        admins_required = d.pop("admins_required", UNSET)

        site_two_step_update = cls(
            enabled=enabled,
            admins_required=admins_required,
        )

        site_two_step_update.additional_properties = d
        return site_two_step_update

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
