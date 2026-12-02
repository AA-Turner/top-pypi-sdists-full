from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_image import MarketplaceImage
    from ..models.marketplace_search_card_fields import MarketplaceSearchCardFields
    from ..models.marketplace_verified_badge_type_0 import MarketplaceVerifiedBadgeType0


T = TypeVar("T", bound="MarketplaceSearchCard")


@_attrs_define
class MarketplaceSearchCard:
    """
    Attributes:
        id (UUID):
        slug (str):
        title (str):
        summary (str):
        vendor_display_name (str): Always "Zinn Digital®" (merchant of record). The vendor's own name is never sent on a
            public or buyer-facing marketplace payload (owner, s1014 MKTPLACE-r1, 2026-10-31).
        domain_masked (str): `site****.com`, or empty. The full value is not in the table this reads — it lives in a
            separate table one authenticated endpoint touches — so this is a column that has never held anything else, not a
            serializer remembering to mask.
        category_path (str):
        price_minor (int):
        price_max_minor (int):
        currency (str):
        delivery_days_min (int):
        rating_score (int): Wilson lower bound × 10000 — not the raw average.
        review_count (int):
        sales_count (int):
        images (list[MarketplaceImage] | Unset): The listing's cover picture (s1014 J39), as a one-item list, or `[]`
            when it has none. Cover only: a card shows one image.
        source_locale (str | Unset): The language the **seller** wrote this listing in (#2606 slice E), or `""` when
            nothing has been translated and the question does not arise. ⭐ The owner's ruling was *"translate it, show the
            original language"* — a machine translation of a third party's sales copy presented as their own words is a
            misattribution, on the page where a buyer is judging that vendor. Render it as *"translated from X"* whenever
            `copy_locale` is set and differs from it.
        copy_locale (str | Unset): The language `title` and `summary` are actually IN — the requested locale when a
            translation was served, `""` when they are the seller's own words. ⛔ Not the locale that was asked for: a
            payload that echoed the request would make a fallback indistinguishable from a translation.
        first_party (bool | Unset): Always true: Zinn Digital® is merchant of record on every marketplace sale, so a
            storefront shows no "by …" byline on any listing (owner, s1014 MKTPLACE-r1, 2026-10-31; supersedes the
            2026-10-29 third-party carve-out).
        published_at (datetime.datetime | None | Unset):
        fields (MarketplaceSearchCardFields | Unset): s1006 (Q59). The listing's value for each FACET of the named
            `type` — Domain Rating, Trust Flow, link type, site language — unwrapped, keyed by field key (the `facets[].key`
            of the same response, whose labels translate them). Empty when no `type` is named. ⛔ Facet keys only: a facet is
            public by construction and a domain is never facetable, so this cannot widen what the endpoint publishes.
        measured_fields (list[str] | Unset): The keys in `fields` whose value Zinn® measured (it carries our
            verification stamp) rather than the seller typing it.
        verified_badge (MarketplaceVerifiedBadgeType0 | None | Unset): s1014 L69 (docs/1068 §9, owner Q8) — the listing-
            level Verified badge. Earned only by a reading Zinn® took itself from the source — Stripe payouts (`revenue`,
            read with the seller's read-only key) or Google Analytics 4 sessions (`traffic`, read over the seller's grant) —
            younger than the staff-set maximum age. Never a figure the seller typed or a file the seller uploaded. It says
            what we read and when, not that the business is good. `null` when the badge switch is off or no reading is fresh
            enough.
    """

    id: UUID
    slug: str
    title: str
    summary: str
    vendor_display_name: str
    domain_masked: str
    category_path: str
    price_minor: int
    price_max_minor: int
    currency: str
    delivery_days_min: int
    rating_score: int
    review_count: int
    sales_count: int
    images: list[MarketplaceImage] | Unset = UNSET
    source_locale: str | Unset = UNSET
    copy_locale: str | Unset = UNSET
    first_party: bool | Unset = UNSET
    published_at: datetime.datetime | None | Unset = UNSET
    fields: MarketplaceSearchCardFields | Unset = UNSET
    measured_fields: list[str] | Unset = UNSET
    verified_badge: MarketplaceVerifiedBadgeType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_verified_badge_type_0 import MarketplaceVerifiedBadgeType0  # noqa: PLC0415

        id = str(self.id)

        slug = self.slug

        title = self.title

        summary = self.summary

        vendor_display_name = self.vendor_display_name

        domain_masked = self.domain_masked

        category_path = self.category_path

        price_minor = self.price_minor

        price_max_minor = self.price_max_minor

        currency = self.currency

        delivery_days_min = self.delivery_days_min

        rating_score = self.rating_score

        review_count = self.review_count

        sales_count = self.sales_count

        images: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = []
            for images_item_data in self.images:
                images_item = images_item_data.to_dict()
                images.append(images_item)

        source_locale = self.source_locale

        copy_locale = self.copy_locale

        first_party = self.first_party

        published_at: None | str | Unset
        if isinstance(self.published_at, Unset):
            published_at = UNSET
        elif isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        fields: dict[str, Any] | Unset = UNSET
        if not isinstance(self.fields, Unset):
            fields = self.fields.to_dict()

        measured_fields: list[str] | Unset = UNSET
        if not isinstance(self.measured_fields, Unset):
            measured_fields = self.measured_fields

        verified_badge: dict[str, Any] | None | Unset
        if isinstance(self.verified_badge, Unset):
            verified_badge = UNSET
        elif isinstance(self.verified_badge, MarketplaceVerifiedBadgeType0):
            verified_badge = self.verified_badge.to_dict()
        else:
            verified_badge = self.verified_badge

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "title": title,
                "summary": summary,
                "vendor_display_name": vendor_display_name,
                "domain_masked": domain_masked,
                "category_path": category_path,
                "price_minor": price_minor,
                "price_max_minor": price_max_minor,
                "currency": currency,
                "delivery_days_min": delivery_days_min,
                "rating_score": rating_score,
                "review_count": review_count,
                "sales_count": sales_count,
            }
        )
        if images is not UNSET:
            field_dict["images"] = images
        if source_locale is not UNSET:
            field_dict["source_locale"] = source_locale
        if copy_locale is not UNSET:
            field_dict["copy_locale"] = copy_locale
        if first_party is not UNSET:
            field_dict["first_party"] = first_party
        if published_at is not UNSET:
            field_dict["published_at"] = published_at
        if fields is not UNSET:
            field_dict["fields"] = fields
        if measured_fields is not UNSET:
            field_dict["measured_fields"] = measured_fields
        if verified_badge is not UNSET:
            field_dict["verified_badge"] = verified_badge

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_image import MarketplaceImage  # noqa: PLC0415
        from ..models.marketplace_search_card_fields import MarketplaceSearchCardFields  # noqa: PLC0415
        from ..models.marketplace_verified_badge_type_0 import MarketplaceVerifiedBadgeType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        title = d.pop("title")

        summary = d.pop("summary")

        vendor_display_name = d.pop("vendor_display_name")

        domain_masked = d.pop("domain_masked")

        category_path = d.pop("category_path")

        price_minor = d.pop("price_minor")

        price_max_minor = d.pop("price_max_minor")

        currency = d.pop("currency")

        delivery_days_min = d.pop("delivery_days_min")

        rating_score = d.pop("rating_score")

        review_count = d.pop("review_count")

        sales_count = d.pop("sales_count")

        _images = d.pop("images", UNSET)
        images: list[MarketplaceImage] | Unset = UNSET
        if _images is not UNSET:
            images = []
            for images_item_data in _images:
                images_item = MarketplaceImage.from_dict(images_item_data)

                images.append(images_item)

        source_locale = d.pop("source_locale", UNSET)

        copy_locale = d.pop("copy_locale", UNSET)

        first_party = d.pop("first_party", UNSET)

        def _parse_published_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                published_at_type_0 = datetime.datetime.fromisoformat(data)

                return published_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        published_at = _parse_published_at(d.pop("published_at", UNSET))

        _fields = d.pop("fields", UNSET)
        fields: MarketplaceSearchCardFields | Unset
        if isinstance(_fields, Unset):
            fields = UNSET
        else:
            fields = MarketplaceSearchCardFields.from_dict(_fields)

        measured_fields = cast(list[str], d.pop("measured_fields", UNSET))

        def _parse_verified_badge(data: object) -> MarketplaceVerifiedBadgeType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_marketplace_verified_badge_type_0 = MarketplaceVerifiedBadgeType0.from_dict(data)

                return componentsschemas_marketplace_verified_badge_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceVerifiedBadgeType0 | None | Unset, data)

        verified_badge = _parse_verified_badge(d.pop("verified_badge", UNSET))

        marketplace_search_card = cls(
            id=id,
            slug=slug,
            title=title,
            summary=summary,
            vendor_display_name=vendor_display_name,
            domain_masked=domain_masked,
            category_path=category_path,
            price_minor=price_minor,
            price_max_minor=price_max_minor,
            currency=currency,
            delivery_days_min=delivery_days_min,
            rating_score=rating_score,
            review_count=review_count,
            sales_count=sales_count,
            images=images,
            source_locale=source_locale,
            copy_locale=copy_locale,
            first_party=first_party,
            published_at=published_at,
            fields=fields,
            measured_fields=measured_fields,
            verified_badge=verified_badge,
        )

        marketplace_search_card.additional_properties = d
        return marketplace_search_card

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
