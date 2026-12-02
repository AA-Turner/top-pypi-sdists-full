from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="GetMarketplaceFreelancerResponse200ListingsItem")


@_attrs_define
class GetMarketplaceFreelancerResponse200ListingsItem:
    """
    Attributes:
        id (UUID | Unset):
        title (str | Unset):
        slug (str | Unset):
        marketplace_key (str | Unset):
        price_minor (int | Unset):
        currency (str | Unset):
    """

    id: UUID | Unset = UNSET
    title: str | Unset = UNSET
    slug: str | Unset = UNSET
    marketplace_key: str | Unset = UNSET
    price_minor: int | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        title = self.title

        slug = self.slug

        marketplace_key = self.marketplace_key

        price_minor = self.price_minor

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if id is not UNSET:
            field_dict["id"] = id
        if title is not UNSET:
            field_dict["title"] = title
        if slug is not UNSET:
            field_dict["slug"] = slug
        if marketplace_key is not UNSET:
            field_dict["marketplace_key"] = marketplace_key
        if price_minor is not UNSET:
            field_dict["price_minor"] = price_minor
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        title = d.pop("title", UNSET)

        slug = d.pop("slug", UNSET)

        marketplace_key = d.pop("marketplace_key", UNSET)

        price_minor = d.pop("price_minor", UNSET)

        currency = d.pop("currency", UNSET)

        get_marketplace_freelancer_response_200_listings_item = cls(
            id=id,
            title=title,
            slug=slug,
            marketplace_key=marketplace_key,
            price_minor=price_minor,
            currency=currency,
        )

        get_marketplace_freelancer_response_200_listings_item.additional_properties = d
        return get_marketplace_freelancer_response_200_listings_item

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
