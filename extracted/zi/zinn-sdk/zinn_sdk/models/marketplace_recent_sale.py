from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceRecentSale")


@_attrs_define
class MarketplaceRecentSale:
    """docs/83 §6's social proof, with its one rule kept: the mask stays on. Selling a site does not make its domain
    public.

        Attributes:
            vertical_key (str):
            title (str):
            price_minor (int):
            currency (str):
            sold_at (datetime.datetime):
            domain_masked (str | Unset):
            category_path (str | Unset):
    """

    vertical_key: str
    title: str
    price_minor: int
    currency: str
    sold_at: datetime.datetime
    domain_masked: str | Unset = UNSET
    category_path: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vertical_key = self.vertical_key

        title = self.title

        price_minor = self.price_minor

        currency = self.currency

        sold_at = self.sold_at.isoformat()

        domain_masked = self.domain_masked

        category_path = self.category_path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vertical_key": vertical_key,
                "title": title,
                "price_minor": price_minor,
                "currency": currency,
                "sold_at": sold_at,
            }
        )
        if domain_masked is not UNSET:
            field_dict["domain_masked"] = domain_masked
        if category_path is not UNSET:
            field_dict["category_path"] = category_path

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vertical_key = d.pop("vertical_key")

        title = d.pop("title")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        sold_at = datetime.datetime.fromisoformat(d.pop("sold_at"))

        domain_masked = d.pop("domain_masked", UNSET)

        category_path = d.pop("category_path", UNSET)

        marketplace_recent_sale = cls(
            vertical_key=vertical_key,
            title=title,
            price_minor=price_minor,
            currency=currency,
            sold_at=sold_at,
            domain_masked=domain_masked,
            category_path=category_path,
        )

        marketplace_recent_sale.additional_properties = d
        return marketplace_recent_sale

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
