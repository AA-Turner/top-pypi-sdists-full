from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_valuation_estimate_adjustments_item_factor import (
    MarketplaceValuationEstimateAdjustmentsItemFactor,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceValuationEstimateAdjustmentsItem")


@_attrs_define
class MarketplaceValuationEstimateAdjustmentsItem:
    """
    Attributes:
        factor (MarketplaceValuationEstimateAdjustmentsItemFactor | Unset):
        bucket (None | str | Unset):
        delta_bps (int | Unset):
        effective_from (datetime.date | None | Unset):
    """

    factor: MarketplaceValuationEstimateAdjustmentsItemFactor | Unset = UNSET
    bucket: None | str | Unset = UNSET
    delta_bps: int | Unset = UNSET
    effective_from: datetime.date | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        factor: str | Unset = UNSET
        if not isinstance(self.factor, Unset):
            factor = self.factor.value

        bucket: None | str | Unset
        if isinstance(self.bucket, Unset):
            bucket = UNSET
        else:
            bucket = self.bucket

        delta_bps = self.delta_bps

        effective_from: None | str | Unset
        if isinstance(self.effective_from, Unset):
            effective_from = UNSET
        elif isinstance(self.effective_from, datetime.date):
            effective_from = self.effective_from.isoformat()
        else:
            effective_from = self.effective_from

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if factor is not UNSET:
            field_dict["factor"] = factor
        if bucket is not UNSET:
            field_dict["bucket"] = bucket
        if delta_bps is not UNSET:
            field_dict["delta_bps"] = delta_bps
        if effective_from is not UNSET:
            field_dict["effective_from"] = effective_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _factor = d.pop("factor", UNSET)
        factor: MarketplaceValuationEstimateAdjustmentsItemFactor | Unset
        if isinstance(_factor, Unset):
            factor = UNSET
        else:
            factor = MarketplaceValuationEstimateAdjustmentsItemFactor(_factor)

        def _parse_bucket(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        bucket = _parse_bucket(d.pop("bucket", UNSET))

        delta_bps = d.pop("delta_bps", UNSET)

        def _parse_effective_from(data: object) -> datetime.date | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_from_type_0 = datetime.date.fromisoformat(data)

                return effective_from_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None | Unset, data)

        effective_from = _parse_effective_from(d.pop("effective_from", UNSET))

        marketplace_valuation_estimate_adjustments_item = cls(
            factor=factor,
            bucket=bucket,
            delta_bps=delta_bps,
            effective_from=effective_from,
        )

        marketplace_valuation_estimate_adjustments_item.additional_properties = d
        return marketplace_valuation_estimate_adjustments_item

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
