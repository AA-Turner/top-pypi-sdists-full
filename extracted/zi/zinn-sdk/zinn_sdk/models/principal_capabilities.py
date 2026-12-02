from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PrincipalCapabilities")


@_attrs_define
class PrincipalCapabilities:
    """What this **deployment** is wired to do — not what this person is permitted to do. ⛔ The two fail differently: a
    missing permission means the control is correctly absent, while a missing capability means the control is present,
    the person is entitled to press it, and the backend refuses **after** a confirmation dialog. A console gates its UI
    on both (#1329).

    `impersonation` — whether staff can open a customer's dashboard as them. True exactly when this deployment holds a
    grant signing key. Wired from the same object the feature uses, so it cannot drift from the behaviour it describes.

        Example:
            {'impersonation': True}

    """

    additional_properties: dict[str, bool] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        principal_capabilities = cls()

        principal_capabilities.additional_properties = d
        return principal_capabilities

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> bool:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: bool) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
