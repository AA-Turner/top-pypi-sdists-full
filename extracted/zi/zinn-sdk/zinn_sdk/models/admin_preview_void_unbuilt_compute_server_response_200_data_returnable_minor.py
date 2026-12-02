from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdminPreviewVoidUnbuiltComputeServerResponse200DataReturnableMinor")


@_attrs_define
class AdminPreviewVoidUnbuiltComputeServerResponse200DataReturnableMinor:
    """Zinn® credit per purse (`trial`, `general`), integer minor units."""

    additional_properties: dict[str, int] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        admin_preview_void_unbuilt_compute_server_response_200_data_returnable_minor = cls()

        admin_preview_void_unbuilt_compute_server_response_200_data_returnable_minor.additional_properties = d
        return admin_preview_void_unbuilt_compute_server_response_200_data_returnable_minor

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> int:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: int) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
