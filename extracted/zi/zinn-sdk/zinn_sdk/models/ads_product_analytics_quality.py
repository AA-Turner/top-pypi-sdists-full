from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_product_analytics_quality_paid_rate import AdsProductAnalyticsQualityPaidRate
    from ..models.ads_product_analytics_quality_rows_item import AdsProductAnalyticsQualityRowsItem
    from ..models.ads_product_analytics_quality_totals import AdsProductAnalyticsQualityTotals


T = TypeVar("T", bound="AdsProductAnalyticsQuality")


@_attrs_define
class AdsProductAnalyticsQuality:
    """
    Attributes:
        totals (AdsProductAnalyticsQualityTotals):
        paid_rate (AdsProductAnalyticsQualityPaidRate):
        average_upgrade_minor (int | None): Integer minor units of `currency`.
        currency (str):
        rows (list[AdsProductAnalyticsQualityRowsItem]):
    """

    totals: AdsProductAnalyticsQualityTotals
    paid_rate: AdsProductAnalyticsQualityPaidRate
    average_upgrade_minor: int | None
    currency: str
    rows: list[AdsProductAnalyticsQualityRowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        totals = self.totals.to_dict()

        paid_rate = self.paid_rate.to_dict()

        average_upgrade_minor: int | None
        average_upgrade_minor = self.average_upgrade_minor

        currency = self.currency

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "totals": totals,
                "paid_rate": paid_rate,
                "average_upgrade_minor": average_upgrade_minor,
                "currency": currency,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_product_analytics_quality_paid_rate import AdsProductAnalyticsQualityPaidRate  # noqa: PLC0415
        from ..models.ads_product_analytics_quality_rows_item import AdsProductAnalyticsQualityRowsItem  # noqa: PLC0415
        from ..models.ads_product_analytics_quality_totals import AdsProductAnalyticsQualityTotals  # noqa: PLC0415

        d = dict(src_dict)
        totals = AdsProductAnalyticsQualityTotals.from_dict(d.pop("totals"))

        paid_rate = AdsProductAnalyticsQualityPaidRate.from_dict(d.pop("paid_rate"))

        def _parse_average_upgrade_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        average_upgrade_minor = _parse_average_upgrade_minor(d.pop("average_upgrade_minor"))

        currency = d.pop("currency")

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AdsProductAnalyticsQualityRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        ads_product_analytics_quality = cls(
            totals=totals,
            paid_rate=paid_rate,
            average_upgrade_minor=average_upgrade_minor,
            currency=currency,
            rows=rows,
        )

        ads_product_analytics_quality.additional_properties = d
        return ads_product_analytics_quality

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
