from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_image import MarketplaceImage
    from ..models.marketplace_latest_card_taxonomy import MarketplaceLatestCardTaxonomy


T = TypeVar("T", bound="MarketplaceLatestCard")


@_attrs_define
class MarketplaceLatestCard:
    """
    Attributes:
        vertical_key (str):
        slug (str):
        title (str):
        price_minor (int):
        currency (str):
        published_at (datetime.datetime):
        vertical_slug (str): The vertical's URL segment in the requested locale.
        taxonomy (MarketplaceLatestCardTaxonomy): The listing's taxonomy values (option KEYS, not labels) for the keys
            it declares: `platform`, `site_type`, `store_type`, `niche` (strings) and `monetization` (array). A key the
            listing does not declare is absent.
        images (list[MarketplaceImage] | Unset): The listing's cover picture (s1014 J39), as a one-item list, or `[]`
            when it has none. Cover only: a card shows one image.
        summary (str | Unset):
        vendor_display_name (str | Unset): Always "Zinn Digital®" (merchant of record). The vendor's own name is never
            sent on a public or buyer-facing marketplace payload (owner, s1014 MKTPLACE-r1, 2026-10-31).
        first_party (bool | Unset): Always true: Zinn Digital® is merchant of record on every marketplace sale, so a
            storefront shows no "by …" byline on any listing (owner, s1014 MKTPLACE-r1, 2026-10-31; supersedes the
            2026-10-29 third-party carve-out).
        domain_masked (str | Unset): `site****.com`. The real value is not in the table this reads.
        price_max_minor (int | Unset):
        rating_score (int | Unset):
        review_count (int | Unset):
        sales_count (int | Unset):
        delivery_days_min (int | Unset):
        category_path (str | Unset):
    """

    vertical_key: str
    slug: str
    title: str
    price_minor: int
    currency: str
    published_at: datetime.datetime
    vertical_slug: str
    taxonomy: MarketplaceLatestCardTaxonomy
    images: list[MarketplaceImage] | Unset = UNSET
    summary: str | Unset = UNSET
    vendor_display_name: str | Unset = UNSET
    first_party: bool | Unset = UNSET
    domain_masked: str | Unset = UNSET
    price_max_minor: int | Unset = UNSET
    rating_score: int | Unset = UNSET
    review_count: int | Unset = UNSET
    sales_count: int | Unset = UNSET
    delivery_days_min: int | Unset = UNSET
    category_path: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vertical_key = self.vertical_key

        slug = self.slug

        title = self.title

        price_minor = self.price_minor

        currency = self.currency

        published_at = self.published_at.isoformat()

        vertical_slug = self.vertical_slug

        taxonomy = self.taxonomy.to_dict()

        images: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = []
            for images_item_data in self.images:
                images_item = images_item_data.to_dict()
                images.append(images_item)

        summary = self.summary

        vendor_display_name = self.vendor_display_name

        first_party = self.first_party

        domain_masked = self.domain_masked

        price_max_minor = self.price_max_minor

        rating_score = self.rating_score

        review_count = self.review_count

        sales_count = self.sales_count

        delivery_days_min = self.delivery_days_min

        category_path = self.category_path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vertical_key": vertical_key,
                "slug": slug,
                "title": title,
                "price_minor": price_minor,
                "currency": currency,
                "published_at": published_at,
                "vertical_slug": vertical_slug,
                "taxonomy": taxonomy,
            }
        )
        if images is not UNSET:
            field_dict["images"] = images
        if summary is not UNSET:
            field_dict["summary"] = summary
        if vendor_display_name is not UNSET:
            field_dict["vendor_display_name"] = vendor_display_name
        if first_party is not UNSET:
            field_dict["first_party"] = first_party
        if domain_masked is not UNSET:
            field_dict["domain_masked"] = domain_masked
        if price_max_minor is not UNSET:
            field_dict["price_max_minor"] = price_max_minor
        if rating_score is not UNSET:
            field_dict["rating_score"] = rating_score
        if review_count is not UNSET:
            field_dict["review_count"] = review_count
        if sales_count is not UNSET:
            field_dict["sales_count"] = sales_count
        if delivery_days_min is not UNSET:
            field_dict["delivery_days_min"] = delivery_days_min
        if category_path is not UNSET:
            field_dict["category_path"] = category_path

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_image import MarketplaceImage  # noqa: PLC0415
        from ..models.marketplace_latest_card_taxonomy import MarketplaceLatestCardTaxonomy  # noqa: PLC0415

        d = dict(src_dict)
        vertical_key = d.pop("vertical_key")

        slug = d.pop("slug")

        title = d.pop("title")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        published_at = datetime.datetime.fromisoformat(d.pop("published_at"))

        vertical_slug = d.pop("vertical_slug")

        taxonomy = MarketplaceLatestCardTaxonomy.from_dict(d.pop("taxonomy"))

        _images = d.pop("images", UNSET)
        images: list[MarketplaceImage] | Unset = UNSET
        if _images is not UNSET:
            images = []
            for images_item_data in _images:
                images_item = MarketplaceImage.from_dict(images_item_data)

                images.append(images_item)

        summary = d.pop("summary", UNSET)

        vendor_display_name = d.pop("vendor_display_name", UNSET)

        first_party = d.pop("first_party", UNSET)

        domain_masked = d.pop("domain_masked", UNSET)

        price_max_minor = d.pop("price_max_minor", UNSET)

        rating_score = d.pop("rating_score", UNSET)

        review_count = d.pop("review_count", UNSET)

        sales_count = d.pop("sales_count", UNSET)

        delivery_days_min = d.pop("delivery_days_min", UNSET)

        category_path = d.pop("category_path", UNSET)

        marketplace_latest_card = cls(
            vertical_key=vertical_key,
            slug=slug,
            title=title,
            price_minor=price_minor,
            currency=currency,
            published_at=published_at,
            vertical_slug=vertical_slug,
            taxonomy=taxonomy,
            images=images,
            summary=summary,
            vendor_display_name=vendor_display_name,
            first_party=first_party,
            domain_masked=domain_masked,
            price_max_minor=price_max_minor,
            rating_score=rating_score,
            review_count=review_count,
            sales_count=sales_count,
            delivery_days_min=delivery_days_min,
            category_path=category_path,
        )

        marketplace_latest_card.additional_properties = d
        return marketplace_latest_card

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
