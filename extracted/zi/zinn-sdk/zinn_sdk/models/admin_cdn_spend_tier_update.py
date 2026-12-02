from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminCdnSpendTierUpdate")


@_attrs_define
class AdminCdnSpendTierUpdate:
    """
    Attributes:
        price_minor (int | Unset):
        extra_micros (int | Unset):
        note (str | Unset):
    """

    price_minor: int | Unset = UNSET
    extra_micros: int | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        price_minor = self.price_minor

        extra_micros = self.extra_micros

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if price_minor is not UNSET:
            field_dict["price_minor"] = price_minor
        if extra_micros is not UNSET:
            field_dict["extra_micros"] = extra_micros
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        price_minor = d.pop("price_minor", UNSET)

        extra_micros = d.pop("extra_micros", UNSET)

        note = d.pop("note", UNSET)

        admin_cdn_spend_tier_update = cls(
            price_minor=price_minor,
            extra_micros=extra_micros,
            note=note,
        )

        admin_cdn_spend_tier_update.additional_properties = d
        return admin_cdn_spend_tier_update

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
