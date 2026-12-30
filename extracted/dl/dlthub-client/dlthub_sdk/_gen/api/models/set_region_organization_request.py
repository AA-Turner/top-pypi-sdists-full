from __future__ import annotations

# Python internals
from collections.abc import Mapping
from typing import Any, Self, TypeVar

# Other libraries
from attrs import define as _attrs_define, field as _attrs_field

T = TypeVar("T", bound="SetRegionOrganizationRequest")


@_attrs_define
class SetRegionOrganizationRequest:
    """
    Attributes:
        dataplane_id (str): Data plane id for the organization's region. Cannot be changed once set.
    """

    dataplane_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dataplane_id = self.dataplane_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dataplane_id": dataplane_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls, src_dict: Mapping[str, Any]) -> Self:
        d = dict(src_dict)
        dataplane_id = d.pop("dataplane_id")

        set_region_organization_request = cls(
            dataplane_id=dataplane_id,
        )

        set_region_organization_request.additional_properties = d
        return set_region_organization_request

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
