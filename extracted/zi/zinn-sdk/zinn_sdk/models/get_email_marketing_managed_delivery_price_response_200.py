from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.get_email_marketing_managed_delivery_price_response_200_currency import (
    GetEmailMarketingManagedDeliveryPriceResponse200Currency,
)
from ..models.get_email_marketing_managed_delivery_price_response_200_data_locations_item import (
    GetEmailMarketingManagedDeliveryPriceResponse200DataLocationsItem,
)

T = TypeVar("T", bound="GetEmailMarketingManagedDeliveryPriceResponse200")


@_attrs_define
class GetEmailMarketingManagedDeliveryPriceResponse200:
    """
    Attributes:
        price_usd_micros_per_1000 (int): Price per 1,000 accepted recipients in USD micros (1200000 = $1.20).
        currency (GetEmailMarketingManagedDeliveryPriceResponse200Currency):
        data_locations (list[GetEmailMarketingManagedDeliveryPriceResponse200DataLocationsItem]): The data locations
            offered today.
        dedicated_ip_price_usd_minor_per_month (int): The dedicated-IP add-on price, USD minor units per month (4900 =
            $49).
    """

    price_usd_micros_per_1000: int
    currency: GetEmailMarketingManagedDeliveryPriceResponse200Currency
    data_locations: list[GetEmailMarketingManagedDeliveryPriceResponse200DataLocationsItem]
    dedicated_ip_price_usd_minor_per_month: int

    def to_dict(self) -> dict[str, Any]:
        price_usd_micros_per_1000 = self.price_usd_micros_per_1000

        currency = self.currency.value

        data_locations = []
        for data_locations_item_data in self.data_locations:
            data_locations_item = data_locations_item_data.value
            data_locations.append(data_locations_item)

        dedicated_ip_price_usd_minor_per_month = self.dedicated_ip_price_usd_minor_per_month

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "price_usd_micros_per_1000": price_usd_micros_per_1000,
                "currency": currency,
                "data_locations": data_locations,
                "dedicated_ip_price_usd_minor_per_month": dedicated_ip_price_usd_minor_per_month,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        price_usd_micros_per_1000 = d.pop("price_usd_micros_per_1000")

        currency = GetEmailMarketingManagedDeliveryPriceResponse200Currency(d.pop("currency"))

        data_locations = []
        _data_locations = d.pop("data_locations")
        for data_locations_item_data in _data_locations:
            data_locations_item = GetEmailMarketingManagedDeliveryPriceResponse200DataLocationsItem(
                data_locations_item_data
            )

            data_locations.append(data_locations_item)

        dedicated_ip_price_usd_minor_per_month = d.pop("dedicated_ip_price_usd_minor_per_month")

        get_email_marketing_managed_delivery_price_response_200 = cls(
            price_usd_micros_per_1000=price_usd_micros_per_1000,
            currency=currency,
            data_locations=data_locations,
            dedicated_ip_price_usd_minor_per_month=dedicated_ip_price_usd_minor_per_month,
        )

        return get_email_marketing_managed_delivery_price_response_200
