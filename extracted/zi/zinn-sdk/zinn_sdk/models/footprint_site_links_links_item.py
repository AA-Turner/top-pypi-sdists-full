from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FootprintSiteLinksLinksItem")


@_attrs_define
class FootprintSiteLinksLinksItem:
    """
    Attributes:
        domain (str):
        severity (str):
        weight (int):
        codes (list[str]):
    """

    domain: str
    severity: str
    weight: int
    codes: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        severity = self.severity

        weight = self.weight

        codes = self.codes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "severity": severity,
                "weight": weight,
                "codes": codes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        severity = d.pop("severity")

        weight = d.pop("weight")

        codes = cast(list[str], d.pop("codes"))

        footprint_site_links_links_item = cls(
            domain=domain,
            severity=severity,
            weight=weight,
            codes=codes,
        )

        footprint_site_links_links_item.additional_properties = d
        return footprint_site_links_links_item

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
