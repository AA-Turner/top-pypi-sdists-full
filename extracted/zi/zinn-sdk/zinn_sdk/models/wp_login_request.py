from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="WpLoginRequest")


@_attrs_define
class WpLoginRequest:
    """Optional body for the one-click WordPress login mint.

    Attributes:
        wp_username (str | Unset): The WordPress user to sign in as. Omit or leave blank for the site's primary
            administrator (the plugin resolves it). Default: ''.
    """

    wp_username: str | Unset = ""
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wp_username = self.wp_username

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if wp_username is not UNSET:
            field_dict["wp_username"] = wp_username

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        wp_username = d.pop("wp_username", UNSET)

        wp_login_request = cls(
            wp_username=wp_username,
        )

        wp_login_request.additional_properties = d
        return wp_login_request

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
