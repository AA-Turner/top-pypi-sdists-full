from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsAnalyticsFx")


@_attrs_define
class AdsAnalyticsFx:
    """
    Attributes:
        from_ (str):
        to (str):
        rate (str): Major-unit multiplier, decimal string.
        as_of (str): When the stored rate was fetched (ISO 8601).
    """

    from_: str
    to: str
    rate: str
    as_of: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from_ = self.from_

        to = self.to

        rate = self.rate

        as_of = self.as_of

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "from": from_,
                "to": to,
                "rate": rate,
                "as_of": as_of,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        from_ = d.pop("from")

        to = d.pop("to")

        rate = d.pop("rate")

        as_of = d.pop("as_of")

        ads_analytics_fx = cls(
            from_=from_,
            to=to,
            rate=rate,
            as_of=as_of,
        )

        ads_analytics_fx.additional_properties = d
        return ads_analytics_fx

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
