from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.tax_rate_coverage_data_item_reason import TaxRateCoverageDataItemReason

T = TypeVar("T", bound="TaxRateCoverageDataItem")


@_attrs_define
class TaxRateCoverageDataItem:
    """
    Attributes:
        jurisdiction (str):
        has_rate (bool): A standard rate is in force for this country today.
        rate_bps (int): The standard rate in force, or `0` when there is none.
        reason (TaxRateCoverageDataItemReason): `ok`, or which of the two ways `rate_bps: 0` arises — `no_rate_row`
            (nothing was ever entered) versus `expired_or_future` (a row exists but its dates do not cover today). Separate
            values because the fix differs: add a rate, versus extend one.
    """

    jurisdiction: str
    has_rate: bool
    rate_bps: int
    reason: TaxRateCoverageDataItemReason
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        jurisdiction = self.jurisdiction

        has_rate = self.has_rate

        rate_bps = self.rate_bps

        reason = self.reason.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "jurisdiction": jurisdiction,
                "has_rate": has_rate,
                "rate_bps": rate_bps,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        jurisdiction = d.pop("jurisdiction")

        has_rate = d.pop("has_rate")

        rate_bps = d.pop("rate_bps")

        reason = TaxRateCoverageDataItemReason(d.pop("reason"))

        tax_rate_coverage_data_item = cls(
            jurisdiction=jurisdiction,
            has_rate=has_rate,
            rate_bps=rate_bps,
            reason=reason,
        )

        tax_rate_coverage_data_item.additional_properties = d
        return tax_rate_coverage_data_item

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
