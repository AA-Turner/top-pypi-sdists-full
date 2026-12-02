from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ZinnCdnZoneMonth")


@_attrs_define
class ZinnCdnZoneMonth:
    """
    Attributes:
        bytes_ (int):
        charged_micros (int):
        owed_micros (int):
        days_billed (int):
    """

    bytes_: int
    charged_micros: int
    owed_micros: int
    days_billed: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        bytes_ = self.bytes_

        charged_micros = self.charged_micros

        owed_micros = self.owed_micros

        days_billed = self.days_billed

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "bytes": bytes_,
                "charged_micros": charged_micros,
                "owed_micros": owed_micros,
                "days_billed": days_billed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        bytes_ = d.pop("bytes")

        charged_micros = d.pop("charged_micros")

        owed_micros = d.pop("owed_micros")

        days_billed = d.pop("days_billed")

        zinn_cdn_zone_month = cls(
            bytes_=bytes_,
            charged_micros=charged_micros,
            owed_micros=owed_micros,
            days_billed=days_billed,
        )

        zinn_cdn_zone_month.additional_properties = d
        return zinn_cdn_zone_month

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
