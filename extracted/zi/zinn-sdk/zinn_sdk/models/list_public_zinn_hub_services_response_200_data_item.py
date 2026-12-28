from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListPublicZinnHubServicesResponse200DataItem")


@_attrs_define
class ListPublicZinnHubServicesResponse200DataItem:
    """
    Attributes:
        title (str):
        url (str):
        price_minor (int): The lowest price of the service.
        price_max_minor (int): The highest price. Above `price_minor`, show "from".
        currency (str):
        vendor_display_name (str):
    """

    title: str
    url: str
    price_minor: int
    price_max_minor: int
    currency: str
    vendor_display_name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        url = self.url

        price_minor = self.price_minor

        price_max_minor = self.price_max_minor

        currency = self.currency

        vendor_display_name = self.vendor_display_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
                "url": url,
                "price_minor": price_minor,
                "price_max_minor": price_max_minor,
                "currency": currency,
                "vendor_display_name": vendor_display_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        url = d.pop("url")

        price_minor = d.pop("price_minor")

        price_max_minor = d.pop("price_max_minor")

        currency = d.pop("currency")

        vendor_display_name = d.pop("vendor_display_name")

        list_public_zinn_hub_services_response_200_data_item = cls(
            title=title,
            url=url,
            price_minor=price_minor,
            price_max_minor=price_max_minor,
            currency=currency,
            vendor_display_name=vendor_display_name,
        )

        list_public_zinn_hub_services_response_200_data_item.additional_properties = d
        return list_public_zinn_hub_services_response_200_data_item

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
