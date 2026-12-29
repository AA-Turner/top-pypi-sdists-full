from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_location_refused_additional_property import ContainerLocationRefusedAdditionalProperty

T = TypeVar("T", bound="ContainerLocationRefused")


@_attrs_define
class ContainerLocationRefused:
    """The plans this location cannot take right now, by plan code, and why: `full`, `closed` (no new apps), `too_big` or
    `paid_only` (free apps run in Nuremberg only). A plan that is not named can be created there.

    """

    additional_properties: dict[str, ContainerLocationRefusedAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        container_location_refused = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = ContainerLocationRefusedAdditionalProperty(prop_dict)

            additional_properties[prop_name] = additional_property

        container_location_refused.additional_properties = additional_properties
        return container_location_refused

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> ContainerLocationRefusedAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: ContainerLocationRefusedAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
