from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DelegationMailMismatchType1")


@_attrs_define
class DelegationMailMismatchType1:
    """
    Attributes:
        published_mx (list[str]):
        zone_mx (list[str]):
        published_spf (str):
        zone_spf (str):
    """

    published_mx: list[str]
    zone_mx: list[str]
    published_spf: str
    zone_spf: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        published_mx = self.published_mx

        zone_mx = self.zone_mx

        published_spf = self.published_spf

        zone_spf = self.zone_spf

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "published_mx": published_mx,
                "zone_mx": zone_mx,
                "published_spf": published_spf,
                "zone_spf": zone_spf,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        published_mx = cast(list[str], d.pop("published_mx"))

        zone_mx = cast(list[str], d.pop("zone_mx"))

        published_spf = d.pop("published_spf")

        zone_spf = d.pop("zone_spf")

        delegation_mail_mismatch_type_1 = cls(
            published_mx=published_mx,
            zone_mx=zone_mx,
            published_spf=published_spf,
            zone_spf=zone_spf,
        )

        delegation_mail_mismatch_type_1.additional_properties = d
        return delegation_mail_mismatch_type_1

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
