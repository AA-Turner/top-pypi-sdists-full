from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_valuation_estimate_asset_class import MarketplaceValuationEstimateAssetClass
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_listing_multiple_type_0 import MarketplaceListingMultipleType0
    from ..models.marketplace_valuation_estimate_adjustments_item import MarketplaceValuationEstimateAdjustmentsItem
    from ..models.marketplace_valuation_estimate_band import MarketplaceValuationEstimateBand
    from ..models.marketplace_valuation_estimate_inputs_item import MarketplaceValuationEstimateInputsItem


T = TypeVar("T", bound="MarketplaceValuationEstimate")


@_attrs_define
class MarketplaceValuationEstimate:
    """s1014 L69 (docs/1068 Q9/Q17) — an ESTIMATE of what a business might sell for, NOT ADVICE and never a promise. Annual
    profit (12 x `monthly_profit_minor`) times the multiple band for the asset class (a dated row with its `source`,
    picked by the profit in US dollars), moved by the dated adjustment rows for age, trend, concentration and
    verification coverage (`adjustments`; a factor with `bucket: null` was not given and moved nothing). Money is
    integer minor units in `currency` (the input's); multiples are hundredths. `inputs` lists every figure used with its
    `basis`: `verified` (read by Zinn® itself), `supplied` (a file the seller uploaded) or `declared` (typed,
    unverified).

        Attributes:
            estimate (bool):
            not_advice (bool):
            asset_class (MarketplaceValuationEstimateAssetClass):
            currency (str):
            monthly_profit_minor (int):
            ttm_profit_minor (int):
            value_low_minor (int):
            value_mid_minor (int):
            value_high_minor (int):
            multiple_low_x100 (int):
            multiple_mid_x100 (int):
            multiple_high_x100 (int):
            adjustment_bps (int):
            band (MarketplaceValuationEstimateBand):
            adjustments (list[MarketplaceValuationEstimateAdjustmentsItem]):
            inputs (list[MarketplaceValuationEstimateInputsItem]):
            computed_at (datetime.datetime):
            listing_id (UUID | Unset):
            multiple (MarketplaceListingMultipleType0 | None | Unset): s1014 L69 (docs/1068 Q17) — the business multiple:
                the asking price divided by the annual profit (12 x the listing's monthly profit), in hundredths (`250` =
                2.50x). An ESTIMATE and NOT ADVICE (`estimate` and `not_advice` are always true). `basis` says where the profit
                came from: `verified` (a reading Zinn® took itself), `supplied` (a file the seller uploaded) or `declared`
                (typed by the seller, unverified). Null when the listing has no positive profit or no price, and while the
                valuation switch is OFF (except a pilot organisation's listings).
            verified_sources (int | Unset):
    """

    estimate: bool
    not_advice: bool
    asset_class: MarketplaceValuationEstimateAssetClass
    currency: str
    monthly_profit_minor: int
    ttm_profit_minor: int
    value_low_minor: int
    value_mid_minor: int
    value_high_minor: int
    multiple_low_x100: int
    multiple_mid_x100: int
    multiple_high_x100: int
    adjustment_bps: int
    band: MarketplaceValuationEstimateBand
    adjustments: list[MarketplaceValuationEstimateAdjustmentsItem]
    inputs: list[MarketplaceValuationEstimateInputsItem]
    computed_at: datetime.datetime
    listing_id: UUID | Unset = UNSET
    multiple: MarketplaceListingMultipleType0 | None | Unset = UNSET
    verified_sources: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_listing_multiple_type_0 import MarketplaceListingMultipleType0  # noqa: PLC0415

        estimate = self.estimate

        not_advice = self.not_advice

        asset_class = self.asset_class.value

        currency = self.currency

        monthly_profit_minor = self.monthly_profit_minor

        ttm_profit_minor = self.ttm_profit_minor

        value_low_minor = self.value_low_minor

        value_mid_minor = self.value_mid_minor

        value_high_minor = self.value_high_minor

        multiple_low_x100 = self.multiple_low_x100

        multiple_mid_x100 = self.multiple_mid_x100

        multiple_high_x100 = self.multiple_high_x100

        adjustment_bps = self.adjustment_bps

        band = self.band.to_dict()

        adjustments = []
        for adjustments_item_data in self.adjustments:
            adjustments_item = adjustments_item_data.to_dict()
            adjustments.append(adjustments_item)

        inputs = []
        for inputs_item_data in self.inputs:
            inputs_item = inputs_item_data.to_dict()
            inputs.append(inputs_item)

        computed_at = self.computed_at.isoformat()

        listing_id: str | Unset = UNSET
        if not isinstance(self.listing_id, Unset):
            listing_id = str(self.listing_id)

        multiple: dict[str, Any] | None | Unset
        if isinstance(self.multiple, Unset):
            multiple = UNSET
        elif isinstance(self.multiple, MarketplaceListingMultipleType0):
            multiple = self.multiple.to_dict()
        else:
            multiple = self.multiple

        verified_sources = self.verified_sources

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "estimate": estimate,
                "not_advice": not_advice,
                "asset_class": asset_class,
                "currency": currency,
                "monthly_profit_minor": monthly_profit_minor,
                "ttm_profit_minor": ttm_profit_minor,
                "value_low_minor": value_low_minor,
                "value_mid_minor": value_mid_minor,
                "value_high_minor": value_high_minor,
                "multiple_low_x100": multiple_low_x100,
                "multiple_mid_x100": multiple_mid_x100,
                "multiple_high_x100": multiple_high_x100,
                "adjustment_bps": adjustment_bps,
                "band": band,
                "adjustments": adjustments,
                "inputs": inputs,
                "computed_at": computed_at,
            }
        )
        if listing_id is not UNSET:
            field_dict["listing_id"] = listing_id
        if multiple is not UNSET:
            field_dict["multiple"] = multiple
        if verified_sources is not UNSET:
            field_dict["verified_sources"] = verified_sources

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_listing_multiple_type_0 import MarketplaceListingMultipleType0  # noqa: PLC0415
        from ..models.marketplace_valuation_estimate_adjustments_item import MarketplaceValuationEstimateAdjustmentsItem  # noqa: PLC0415
        from ..models.marketplace_valuation_estimate_band import MarketplaceValuationEstimateBand  # noqa: PLC0415
        from ..models.marketplace_valuation_estimate_inputs_item import MarketplaceValuationEstimateInputsItem  # noqa: PLC0415

        d = dict(src_dict)
        estimate = d.pop("estimate")

        not_advice = d.pop("not_advice")

        asset_class = MarketplaceValuationEstimateAssetClass(d.pop("asset_class"))

        currency = d.pop("currency")

        monthly_profit_minor = d.pop("monthly_profit_minor")

        ttm_profit_minor = d.pop("ttm_profit_minor")

        value_low_minor = d.pop("value_low_minor")

        value_mid_minor = d.pop("value_mid_minor")

        value_high_minor = d.pop("value_high_minor")

        multiple_low_x100 = d.pop("multiple_low_x100")

        multiple_mid_x100 = d.pop("multiple_mid_x100")

        multiple_high_x100 = d.pop("multiple_high_x100")

        adjustment_bps = d.pop("adjustment_bps")

        band = MarketplaceValuationEstimateBand.from_dict(d.pop("band"))

        adjustments = []
        _adjustments = d.pop("adjustments")
        for adjustments_item_data in _adjustments:
            adjustments_item = MarketplaceValuationEstimateAdjustmentsItem.from_dict(adjustments_item_data)

            adjustments.append(adjustments_item)

        inputs = []
        _inputs = d.pop("inputs")
        for inputs_item_data in _inputs:
            inputs_item = MarketplaceValuationEstimateInputsItem.from_dict(inputs_item_data)

            inputs.append(inputs_item)

        computed_at = datetime.datetime.fromisoformat(d.pop("computed_at"))

        _listing_id = d.pop("listing_id", UNSET)
        listing_id: UUID | Unset
        if isinstance(_listing_id, Unset):
            listing_id = UNSET
        else:
            listing_id = UUID(_listing_id)

        def _parse_multiple(data: object) -> MarketplaceListingMultipleType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_marketplace_listing_multiple_type_0 = MarketplaceListingMultipleType0.from_dict(data)

                return componentsschemas_marketplace_listing_multiple_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceListingMultipleType0 | None | Unset, data)

        multiple = _parse_multiple(d.pop("multiple", UNSET))

        verified_sources = d.pop("verified_sources", UNSET)

        marketplace_valuation_estimate = cls(
            estimate=estimate,
            not_advice=not_advice,
            asset_class=asset_class,
            currency=currency,
            monthly_profit_minor=monthly_profit_minor,
            ttm_profit_minor=ttm_profit_minor,
            value_low_minor=value_low_minor,
            value_mid_minor=value_mid_minor,
            value_high_minor=value_high_minor,
            multiple_low_x100=multiple_low_x100,
            multiple_mid_x100=multiple_mid_x100,
            multiple_high_x100=multiple_high_x100,
            adjustment_bps=adjustment_bps,
            band=band,
            adjustments=adjustments,
            inputs=inputs,
            computed_at=computed_at,
            listing_id=listing_id,
            multiple=multiple,
            verified_sources=verified_sources,
        )

        marketplace_valuation_estimate.additional_properties = d
        return marketplace_valuation_estimate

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
