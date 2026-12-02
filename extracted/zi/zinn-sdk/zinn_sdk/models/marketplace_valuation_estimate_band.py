from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceValuationEstimateBand")


@_attrs_define
class MarketplaceValuationEstimateBand:
    """
    Attributes:
        profit_from_usd_minor (int | Unset):
        multiple_low_x100 (int | Unset):
        multiple_mid_x100 (int | Unset):
        multiple_high_x100 (int | Unset):
        source (str | Unset):
        effective_from (datetime.date | Unset):
    """

    profit_from_usd_minor: int | Unset = UNSET
    multiple_low_x100: int | Unset = UNSET
    multiple_mid_x100: int | Unset = UNSET
    multiple_high_x100: int | Unset = UNSET
    source: str | Unset = UNSET
    effective_from: datetime.date | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        profit_from_usd_minor = self.profit_from_usd_minor

        multiple_low_x100 = self.multiple_low_x100

        multiple_mid_x100 = self.multiple_mid_x100

        multiple_high_x100 = self.multiple_high_x100

        source = self.source

        effective_from: str | Unset = UNSET
        if not isinstance(self.effective_from, Unset):
            effective_from = self.effective_from.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if profit_from_usd_minor is not UNSET:
            field_dict["profit_from_usd_minor"] = profit_from_usd_minor
        if multiple_low_x100 is not UNSET:
            field_dict["multiple_low_x100"] = multiple_low_x100
        if multiple_mid_x100 is not UNSET:
            field_dict["multiple_mid_x100"] = multiple_mid_x100
        if multiple_high_x100 is not UNSET:
            field_dict["multiple_high_x100"] = multiple_high_x100
        if source is not UNSET:
            field_dict["source"] = source
        if effective_from is not UNSET:
            field_dict["effective_from"] = effective_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        profit_from_usd_minor = d.pop("profit_from_usd_minor", UNSET)

        multiple_low_x100 = d.pop("multiple_low_x100", UNSET)

        multiple_mid_x100 = d.pop("multiple_mid_x100", UNSET)

        multiple_high_x100 = d.pop("multiple_high_x100", UNSET)

        source = d.pop("source", UNSET)

        _effective_from = d.pop("effective_from", UNSET)
        effective_from: datetime.date | Unset
        if isinstance(_effective_from, Unset):
            effective_from = UNSET
        else:
            effective_from = datetime.date.fromisoformat(_effective_from)

        marketplace_valuation_estimate_band = cls(
            profit_from_usd_minor=profit_from_usd_minor,
            multiple_low_x100=multiple_low_x100,
            multiple_mid_x100=multiple_mid_x100,
            multiple_high_x100=multiple_high_x100,
            source=source,
            effective_from=effective_from,
        )

        marketplace_valuation_estimate_band.additional_properties = d
        return marketplace_valuation_estimate_band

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
