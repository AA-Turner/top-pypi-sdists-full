from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_valuation_rows_adjustments_item import MarketplaceValuationRowsAdjustmentsItem
    from ..models.marketplace_valuation_rows_bands_item import MarketplaceValuationRowsBandsItem
    from ..models.marketplace_valuation_rows_factors import MarketplaceValuationRowsFactors


T = TypeVar("T", bound="MarketplaceValuationRows")


@_attrs_define
class MarketplaceValuationRows:
    """s1014 L69 (docs/1068 Q9) — every dated multiple band and adjustment row, newest first per key; `in_force` marks the
    row that applies today. Rows are never edited or deleted.

        Attributes:
            bands (list[MarketplaceValuationRowsBandsItem] | Unset):
            adjustments (list[MarketplaceValuationRowsAdjustmentsItem] | Unset):
            asset_classes (list[str] | Unset):
            factors (MarketplaceValuationRowsFactors | Unset):
    """

    bands: list[MarketplaceValuationRowsBandsItem] | Unset = UNSET
    adjustments: list[MarketplaceValuationRowsAdjustmentsItem] | Unset = UNSET
    asset_classes: list[str] | Unset = UNSET
    factors: MarketplaceValuationRowsFactors | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        bands: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.bands, Unset):
            bands = []
            for bands_item_data in self.bands:
                bands_item = bands_item_data.to_dict()
                bands.append(bands_item)

        adjustments: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.adjustments, Unset):
            adjustments = []
            for adjustments_item_data in self.adjustments:
                adjustments_item = adjustments_item_data.to_dict()
                adjustments.append(adjustments_item)

        asset_classes: list[str] | Unset = UNSET
        if not isinstance(self.asset_classes, Unset):
            asset_classes = self.asset_classes

        factors: dict[str, Any] | Unset = UNSET
        if not isinstance(self.factors, Unset):
            factors = self.factors.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if bands is not UNSET:
            field_dict["bands"] = bands
        if adjustments is not UNSET:
            field_dict["adjustments"] = adjustments
        if asset_classes is not UNSET:
            field_dict["asset_classes"] = asset_classes
        if factors is not UNSET:
            field_dict["factors"] = factors

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_valuation_rows_adjustments_item import MarketplaceValuationRowsAdjustmentsItem  # noqa: PLC0415
        from ..models.marketplace_valuation_rows_bands_item import MarketplaceValuationRowsBandsItem  # noqa: PLC0415
        from ..models.marketplace_valuation_rows_factors import MarketplaceValuationRowsFactors  # noqa: PLC0415

        d = dict(src_dict)
        _bands = d.pop("bands", UNSET)
        bands: list[MarketplaceValuationRowsBandsItem] | Unset = UNSET
        if _bands is not UNSET:
            bands = []
            for bands_item_data in _bands:
                bands_item = MarketplaceValuationRowsBandsItem.from_dict(bands_item_data)

                bands.append(bands_item)

        _adjustments = d.pop("adjustments", UNSET)
        adjustments: list[MarketplaceValuationRowsAdjustmentsItem] | Unset = UNSET
        if _adjustments is not UNSET:
            adjustments = []
            for adjustments_item_data in _adjustments:
                adjustments_item = MarketplaceValuationRowsAdjustmentsItem.from_dict(adjustments_item_data)

                adjustments.append(adjustments_item)

        asset_classes = cast(list[str], d.pop("asset_classes", UNSET))

        _factors = d.pop("factors", UNSET)
        factors: MarketplaceValuationRowsFactors | Unset
        if isinstance(_factors, Unset):
            factors = UNSET
        else:
            factors = MarketplaceValuationRowsFactors.from_dict(_factors)

        marketplace_valuation_rows = cls(
            bands=bands,
            adjustments=adjustments,
            asset_classes=asset_classes,
            factors=factors,
        )

        marketplace_valuation_rows.additional_properties = d
        return marketplace_valuation_rows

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
