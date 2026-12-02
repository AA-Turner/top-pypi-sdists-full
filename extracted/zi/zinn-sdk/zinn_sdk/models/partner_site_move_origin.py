from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerSiteMoveOrigin")


@_attrs_define
class PartnerSiteMoveOrigin:
    """What the domain's web record must point at. Publish an `A` to each `a` address; `aaaa` is empty while the box has no
    IPv6 — publish no `AAAA` then.

        Attributes:
            a (list[str]):
            aaaa (list[str]):
            cname (str):
    """

    a: list[str]
    aaaa: list[str]
    cname: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        a = self.a

        aaaa = self.aaaa

        cname = self.cname

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "a": a,
                "aaaa": aaaa,
                "cname": cname,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        a = cast(list[str], d.pop("a"))

        aaaa = cast(list[str], d.pop("aaaa"))

        cname = d.pop("cname")

        partner_site_move_origin = cls(
            a=a,
            aaaa=aaaa,
            cname=cname,
        )

        partner_site_move_origin.additional_properties = d
        return partner_site_move_origin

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
