from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_offer_listings_listings_item_packages_item import SeoOfferListingsListingsItemPackagesItem


T = TypeVar("T", bound="SeoOfferListingsListingsItem")


@_attrs_define
class SeoOfferListingsListingsItem:
    """
    Attributes:
        id (UUID):
        title (str):
        summary (str):
        category (str):
        rating (int):
        sales (int):
        packages (list[SeoOfferListingsListingsItemPackagesItem]):
    """

    id: UUID
    title: str
    summary: str
    category: str
    rating: int
    sales: int
    packages: list[SeoOfferListingsListingsItemPackagesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        summary = self.summary

        category = self.category

        rating = self.rating

        sales = self.sales

        packages = []
        for packages_item_data in self.packages:
            packages_item = packages_item_data.to_dict()
            packages.append(packages_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "summary": summary,
                "category": category,
                "rating": rating,
                "sales": sales,
                "packages": packages,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_offer_listings_listings_item_packages_item import SeoOfferListingsListingsItemPackagesItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        summary = d.pop("summary")

        category = d.pop("category")

        rating = d.pop("rating")

        sales = d.pop("sales")

        packages = []
        _packages = d.pop("packages")
        for packages_item_data in _packages:
            packages_item = SeoOfferListingsListingsItemPackagesItem.from_dict(packages_item_data)

            packages.append(packages_item)

        seo_offer_listings_listings_item = cls(
            id=id,
            title=title,
            summary=summary,
            category=category,
            rating=rating,
            sales=sales,
            packages=packages,
        )

        seo_offer_listings_listings_item.additional_properties = d
        return seo_offer_listings_listings_item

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
