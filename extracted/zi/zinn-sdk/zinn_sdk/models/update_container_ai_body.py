from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="UpdateContainerAiBody")


@_attrs_define
class UpdateContainerAiBody:
    """
    Attributes:
        enabled (bool | Unset):
        monthly_limit_minor (int | Unset): The most the app may be charged in a calendar month, in US cents.
        new_key (bool | Unset):
    """

    enabled: bool | Unset = UNSET
    monthly_limit_minor: int | Unset = UNSET
    new_key: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        monthly_limit_minor = self.monthly_limit_minor

        new_key = self.new_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if monthly_limit_minor is not UNSET:
            field_dict["monthly_limit_minor"] = monthly_limit_minor
        if new_key is not UNSET:
            field_dict["new_key"] = new_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        monthly_limit_minor = d.pop("monthly_limit_minor", UNSET)

        new_key = d.pop("new_key", UNSET)

        update_container_ai_body = cls(
            enabled=enabled,
            monthly_limit_minor=monthly_limit_minor,
            new_key=new_key,
        )

        update_container_ai_body.additional_properties = d
        return update_container_ai_body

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
