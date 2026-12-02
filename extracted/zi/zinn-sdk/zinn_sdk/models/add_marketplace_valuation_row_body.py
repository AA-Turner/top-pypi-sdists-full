from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.add_marketplace_valuation_row_body_asset_class import AddMarketplaceValuationRowBodyAssetClass
from ..models.add_marketplace_valuation_row_body_factor import AddMarketplaceValuationRowBodyFactor
from ..models.add_marketplace_valuation_row_body_kind import AddMarketplaceValuationRowBodyKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AddMarketplaceValuationRowBody")


@_attrs_define
class AddMarketplaceValuationRowBody:
    """
    Attributes:
        kind (AddMarketplaceValuationRowBodyKind):
        effective_from (datetime.date):
        source (str):
        asset_class (AddMarketplaceValuationRowBodyAssetClass | Unset):
        profit_from_usd_minor (int | Unset):
        multiple_low_x100 (int | Unset):
        multiple_mid_x100 (int | Unset):
        multiple_high_x100 (int | Unset):
        factor (AddMarketplaceValuationRowBodyFactor | Unset):
        bucket (str | Unset):
        delta_bps (int | Unset):
    """

    kind: AddMarketplaceValuationRowBodyKind
    effective_from: datetime.date
    source: str
    asset_class: AddMarketplaceValuationRowBodyAssetClass | Unset = UNSET
    profit_from_usd_minor: int | Unset = UNSET
    multiple_low_x100: int | Unset = UNSET
    multiple_mid_x100: int | Unset = UNSET
    multiple_high_x100: int | Unset = UNSET
    factor: AddMarketplaceValuationRowBodyFactor | Unset = UNSET
    bucket: str | Unset = UNSET
    delta_bps: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        effective_from = self.effective_from.isoformat()

        source = self.source

        asset_class: str | Unset = UNSET
        if not isinstance(self.asset_class, Unset):
            asset_class = self.asset_class.value

        profit_from_usd_minor = self.profit_from_usd_minor

        multiple_low_x100 = self.multiple_low_x100

        multiple_mid_x100 = self.multiple_mid_x100

        multiple_high_x100 = self.multiple_high_x100

        factor: str | Unset = UNSET
        if not isinstance(self.factor, Unset):
            factor = self.factor.value

        bucket = self.bucket

        delta_bps = self.delta_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "effective_from": effective_from,
                "source": source,
            }
        )
        if asset_class is not UNSET:
            field_dict["asset_class"] = asset_class
        if profit_from_usd_minor is not UNSET:
            field_dict["profit_from_usd_minor"] = profit_from_usd_minor
        if multiple_low_x100 is not UNSET:
            field_dict["multiple_low_x100"] = multiple_low_x100
        if multiple_mid_x100 is not UNSET:
            field_dict["multiple_mid_x100"] = multiple_mid_x100
        if multiple_high_x100 is not UNSET:
            field_dict["multiple_high_x100"] = multiple_high_x100
        if factor is not UNSET:
            field_dict["factor"] = factor
        if bucket is not UNSET:
            field_dict["bucket"] = bucket
        if delta_bps is not UNSET:
            field_dict["delta_bps"] = delta_bps

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = AddMarketplaceValuationRowBodyKind(d.pop("kind"))

        effective_from = datetime.date.fromisoformat(d.pop("effective_from"))

        source = d.pop("source")

        _asset_class = d.pop("asset_class", UNSET)
        asset_class: AddMarketplaceValuationRowBodyAssetClass | Unset
        if isinstance(_asset_class, Unset):
            asset_class = UNSET
        else:
            asset_class = AddMarketplaceValuationRowBodyAssetClass(_asset_class)

        profit_from_usd_minor = d.pop("profit_from_usd_minor", UNSET)

        multiple_low_x100 = d.pop("multiple_low_x100", UNSET)

        multiple_mid_x100 = d.pop("multiple_mid_x100", UNSET)

        multiple_high_x100 = d.pop("multiple_high_x100", UNSET)

        _factor = d.pop("factor", UNSET)
        factor: AddMarketplaceValuationRowBodyFactor | Unset
        if isinstance(_factor, Unset):
            factor = UNSET
        else:
            factor = AddMarketplaceValuationRowBodyFactor(_factor)

        bucket = d.pop("bucket", UNSET)

        delta_bps = d.pop("delta_bps", UNSET)

        add_marketplace_valuation_row_body = cls(
            kind=kind,
            effective_from=effective_from,
            source=source,
            asset_class=asset_class,
            profit_from_usd_minor=profit_from_usd_minor,
            multiple_low_x100=multiple_low_x100,
            multiple_mid_x100=multiple_mid_x100,
            multiple_high_x100=multiple_high_x100,
            factor=factor,
            bucket=bucket,
            delta_bps=delta_bps,
        )

        add_marketplace_valuation_row_body.additional_properties = d
        return add_marketplace_valuation_row_body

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
