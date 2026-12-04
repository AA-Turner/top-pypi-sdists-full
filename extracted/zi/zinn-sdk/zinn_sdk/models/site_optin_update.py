from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_optin_update_mode import SiteOptinUpdateMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteOptinUpdate")


@_attrs_define
class SiteOptinUpdate:
    """
    Attributes:
        mode (SiteOptinUpdateMode | Unset):
        category (str | Unset):
    """

    mode: SiteOptinUpdateMode | Unset = UNSET
    category: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mode: str | Unset = UNSET
        if not isinstance(self.mode, Unset):
            mode = self.mode.value

        category = self.category

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if mode is not UNSET:
            field_dict["mode"] = mode
        if category is not UNSET:
            field_dict["category"] = category

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _mode = d.pop("mode", UNSET)
        mode: SiteOptinUpdateMode | Unset
        if isinstance(_mode, Unset):
            mode = UNSET
        else:
            mode = SiteOptinUpdateMode(_mode)

        category = d.pop("category", UNSET)

        site_optin_update = cls(
            mode=mode,
            category=category,
        )

        site_optin_update.additional_properties = d
        return site_optin_update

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
