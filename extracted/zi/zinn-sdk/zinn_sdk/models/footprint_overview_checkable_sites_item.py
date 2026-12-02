from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FootprintOverviewCheckableSitesItem")


@_attrs_define
class FootprintOverviewCheckableSitesItem:
    """
    Attributes:
        domain (str):
        hosted (bool): Hosted with us (`false` = added as hosted elsewhere).
    """

    domain: str
    hosted: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        hosted = self.hosted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "hosted": hosted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        hosted = d.pop("hosted")

        footprint_overview_checkable_sites_item = cls(
            domain=domain,
            hosted=hosted,
        )

        footprint_overview_checkable_sites_item.additional_properties = d
        return footprint_overview_checkable_sites_item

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
