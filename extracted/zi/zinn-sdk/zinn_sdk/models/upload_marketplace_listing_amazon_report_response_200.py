from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.upload_marketplace_listing_amazon_report_response_200_variant import (
    UploadMarketplaceListingAmazonReportResponse200Variant,
)

T = TypeVar("T", bound="UploadMarketplaceListingAmazonReportResponse200")


@_attrs_define
class UploadMarketplaceListingAmazonReportResponse200:
    """
    Attributes:
        net_proceeds (int): Whole units of `currency`.
        net_proceeds_monthly_avg (int):
        product_sales (int):
        net_proceeds_minor (int): Minor units of `currency`.
        product_sales_minor (int):
        currency (str):
        months (int):
        period_from (str):
        period_to (str):
        orders (int):
        refunds (int):
        variant (UploadMarketplaceListingAmazonReportResponse200Variant):
        verified_at (datetime.datetime):
    """

    net_proceeds: int
    net_proceeds_monthly_avg: int
    product_sales: int
    net_proceeds_minor: int
    product_sales_minor: int
    currency: str
    months: int
    period_from: str
    period_to: str
    orders: int
    refunds: int
    variant: UploadMarketplaceListingAmazonReportResponse200Variant
    verified_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        net_proceeds = self.net_proceeds

        net_proceeds_monthly_avg = self.net_proceeds_monthly_avg

        product_sales = self.product_sales

        net_proceeds_minor = self.net_proceeds_minor

        product_sales_minor = self.product_sales_minor

        currency = self.currency

        months = self.months

        period_from = self.period_from

        period_to = self.period_to

        orders = self.orders

        refunds = self.refunds

        variant = self.variant.value

        verified_at = self.verified_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "net_proceeds": net_proceeds,
                "net_proceeds_monthly_avg": net_proceeds_monthly_avg,
                "product_sales": product_sales,
                "net_proceeds_minor": net_proceeds_minor,
                "product_sales_minor": product_sales_minor,
                "currency": currency,
                "months": months,
                "period_from": period_from,
                "period_to": period_to,
                "orders": orders,
                "refunds": refunds,
                "variant": variant,
                "verified_at": verified_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        net_proceeds = d.pop("net_proceeds")

        net_proceeds_monthly_avg = d.pop("net_proceeds_monthly_avg")

        product_sales = d.pop("product_sales")

        net_proceeds_minor = d.pop("net_proceeds_minor")

        product_sales_minor = d.pop("product_sales_minor")

        currency = d.pop("currency")

        months = d.pop("months")

        period_from = d.pop("period_from")

        period_to = d.pop("period_to")

        orders = d.pop("orders")

        refunds = d.pop("refunds")

        variant = UploadMarketplaceListingAmazonReportResponse200Variant(d.pop("variant"))

        verified_at = datetime.datetime.fromisoformat(d.pop("verified_at"))

        upload_marketplace_listing_amazon_report_response_200 = cls(
            net_proceeds=net_proceeds,
            net_proceeds_monthly_avg=net_proceeds_monthly_avg,
            product_sales=product_sales,
            net_proceeds_minor=net_proceeds_minor,
            product_sales_minor=product_sales_minor,
            currency=currency,
            months=months,
            period_from=period_from,
            period_to=period_to,
            orders=orders,
            refunds=refunds,
            variant=variant,
            verified_at=verified_at,
        )

        upload_marketplace_listing_amazon_report_response_200.additional_properties = d
        return upload_marketplace_listing_amazon_report_response_200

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
