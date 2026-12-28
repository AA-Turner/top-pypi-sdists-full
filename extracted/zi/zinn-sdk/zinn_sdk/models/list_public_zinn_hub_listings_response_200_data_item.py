from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_public_zinn_hub_listings_response_200_data_item_kind import (
    ListPublicZinnHubListingsResponse200DataItemKind,
)

T = TypeVar("T", bound="ListPublicZinnHubListingsResponse200DataItem")


@_attrs_define
class ListPublicZinnHubListingsResponse200DataItem:
    """
    Attributes:
        title (str):
        url (str):
        vertical_key (str):
        kind (ListPublicZinnHubListingsResponse200DataItemKind):
        price_minor (int):
        currency (str):
    """

    title: str
    url: str
    vertical_key: str
    kind: ListPublicZinnHubListingsResponse200DataItemKind
    price_minor: int
    currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        title = self.title

        url = self.url

        vertical_key = self.vertical_key

        kind = self.kind.value

        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "title": title,
                "url": url,
                "vertical_key": vertical_key,
                "kind": kind,
                "price_minor": price_minor,
                "currency": currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        title = d.pop("title")

        url = d.pop("url")

        vertical_key = d.pop("vertical_key")

        kind = ListPublicZinnHubListingsResponse200DataItemKind(d.pop("kind"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        list_public_zinn_hub_listings_response_200_data_item = cls(
            title=title,
            url=url,
            vertical_key=vertical_key,
            kind=kind,
            price_minor=price_minor,
            currency=currency,
        )

        list_public_zinn_hub_listings_response_200_data_item.additional_properties = d
        return list_public_zinn_hub_listings_response_200_data_item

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
