from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_public_listing_hosted_with_zinn import MarketplacePublicListingHostedWithZinn
from ..models.marketplace_storefront_layout import MarketplaceStorefrontLayout
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_faq import MarketplaceFaq
    from ..models.marketplace_image import MarketplaceImage
    from ..models.marketplace_inclusion_item import MarketplaceInclusionItem
    from ..models.marketplace_listing_multiple_type_0 import MarketplaceListingMultipleType0
    from ..models.marketplace_package import MarketplacePackage
    from ..models.marketplace_public_field import MarketplacePublicField
    from ..models.marketplace_public_listing_guarantee_type_0 import MarketplacePublicListingGuaranteeType0
    from ..models.marketplace_public_listing_requirements_item import MarketplacePublicListingRequirementsItem
    from ..models.marketplace_verified_badge_type_0 import MarketplaceVerifiedBadgeType0
    from ..models.marketplace_verified_revenue import MarketplaceVerifiedRevenue
    from ..models.marketplace_verified_traffic import MarketplaceVerifiedTraffic


T = TypeVar("T", bound="MarketplacePublicListing")


@_attrs_define
class MarketplacePublicListing:
    """
    Attributes:
        id (UUID):
        slug (str):
        title (str):
        summary (str):
        marketplace_key (str):
        listing_type_key (str):
        schema_version (int):
        vendor_display_name (str): Always "Zinn Digital®" (merchant of record). The vendor's own name is never sent on a
            public or buyer-facing marketplace payload.
        price_minor (int):
        price_max_minor (int):
        currency (str):
        sales_count (int):
        fields (list[MarketplacePublicField]):
        packages (list[MarketplacePackage]):
        source_locale (str | Unset): The language the **seller** wrote this listing in (slice E), or `""` when nothing
            has been translated and the question does not arise. ⭐ The was *"translate it, show the original language"* — a
            machine translation of a third party's sales copy presented as their own words is a misattribution, on the page
            where a buyer is judging that vendor. Render it as *"translated from X"* whenever `copy_locale` is set and
            differs from it.
        copy_locale (str | Unset): The language `title` and `summary` are actually IN — the requested locale when a
            translation was served, `""` when they are the seller's own words. ⛔ Not the locale that was asked for: a
            payload that echoed the request would make a fallback indistinguishable from a translation.
        images (list[MarketplaceImage] | Unset): Cover first, so a client that renders only the first entry renders the
            right one without knowing the rule. Empty until the seller uploads one.
        storefront_layout (MarketplaceStorefrontLayout | Unset): How a vertical's results are laid out on the public
            storefront. A column on the vertical rather than a constant in the frontend, so adding a vertical stays admin
            data entry.
        category_path (None | str | Unset):
        first_party (bool | Unset): Always true: Zinn Digital® is merchant of record on every marketplace sale, so a
            storefront shows no "by …" byline on any listing (supersedes the 2026-10-29 third-party carve-out).
        guarantee (MarketplacePublicListingGuaranteeType0 | None | Unset): The free replacement guarantee on a link
            listing (owner [A129]/[A282], 2026-11-26): the seller replaces a link that goes down inside the term, free.
            Twelve months when the seller set none; a monthly rental is guaranteed for its paid period; never longer than
            `link_duration`. `heading` and `label` are in the requested locale. Null for a listing type that sells no link.
        has_reveal (bool | Unset): Whether this listing holds an identifying value behind a mask (a domain shown as
            `site****.com`), so `revealMarketplaceListing` has something to return. False for a service listing, which masks
            nothing: a signed-in buyer is offered no "show the full details" panel there, rather than one that always fails.
        requirements (list[MarketplacePublicListingRequirementsItem] | Unset): The questions a buyer answers at the buy
            step, BEFORE paying, in the reader's language: the listing type's brief questions followed by the seller's own
            (the same document the sale freezes). Send the answers as `requirements` on the `marketplace_package` basket
            line; the seller's delivery clock then starts the moment the order is paid. Empty when the listing asks nothing.
        published_at (datetime.datetime | None | Unset):
        inclusion_items (list[MarketplaceInclusionItem] | Unset): What a buyer gets, shown BEFORE they pay, translated
            for the reader with `source_locale` on each translated row.
        inclusion_revision (int | Unset):
        description (str | Unset): The long description, plain text, translated for the reader (falls back per string to
            the source).
        faqs (list[MarketplaceFaq] | Unset): The FAQ, translated for the reader; the page's `FAQPage` is built from it.
        hosted_with_zinn (MarketplacePublicListingHostedWithZinn | Unset): `site` or `domain` when the asset is hosted
            with Zinn® — it moves to the buyer automatically, and measured fields marked `measured_by: platform` came from
            our own servers. Empty otherwise.
        verified_traffic (MarketplaceVerifiedTraffic | Unset): Q287 — "GA4 verified traffic": read from the seller's own
            GA4 property, which measures this listing's host. Empty (`{}`) when the listing has none, or when Google stopped
            accepting the seller's grant (a number we cannot re-check is not shown as verified).
        verified_revenue (MarketplaceVerifiedRevenue | Unset): Monthly recurring revenue of the business's ACTIVE Stripe
            subscriptions, read by Zinn® with the seller's read-only key and normalised to a month. `mrr_minor` is in the
            Stripe account's own `currency`; `mrr_usd_minor` is the same converted to US dollars at the marketplace's
            exchange rate (`rate` units of `currency` per dollar), or null when no current rate exists. `kept_verified` is
            true while the seller keeps it refreshed weekly. An empty object when there is no reading with a known MRR.
        verified_badge (MarketplaceVerifiedBadgeType0 | None | Unset): The listing-level Verified badge. Earned only by
            a reading Zinn® took itself from the source — Stripe payouts (`revenue`, read with the seller's read-only key)
            or Google Analytics 4 sessions (`traffic`, read over the seller's grant) — younger than the staff-set maximum
            age. Never a figure the seller typed or a file the seller uploaded. It says what we read and when, not that the
            business is good. `null` when the badge switch is off or no reading is fresh enough.
        multiple (MarketplaceListingMultipleType0 | None | Unset): The business multiple: the asking price divided by
            the annual profit (12 x the listing's monthly profit), in hundredths (`250` = 2.50x). An ESTIMATE and NOT ADVICE
            (`estimate` and `not_advice` are always true). `basis` says where the profit came from: `verified` (a reading
            Zinn® took itself), `supplied` (a file the seller uploaded) or `declared` (typed by the seller, unverified).
            Null when the listing has no positive profit or no price, and while the valuation switch is OFF (except a pilot
            organisation's listings).
        under_offer (bool | Unset): The seller has accepted an offer on this business, so only that buyer can buy it. It
            is false again when the deal ends or its 30 days run out.
    """

    id: UUID
    slug: str
    title: str
    summary: str
    marketplace_key: str
    listing_type_key: str
    schema_version: int
    vendor_display_name: str
    price_minor: int
    price_max_minor: int
    currency: str
    sales_count: int
    fields: list[MarketplacePublicField]
    packages: list[MarketplacePackage]
    source_locale: str | Unset = UNSET
    copy_locale: str | Unset = UNSET
    images: list[MarketplaceImage] | Unset = UNSET
    storefront_layout: MarketplaceStorefrontLayout | Unset = UNSET
    category_path: None | str | Unset = UNSET
    first_party: bool | Unset = UNSET
    guarantee: MarketplacePublicListingGuaranteeType0 | None | Unset = UNSET
    has_reveal: bool | Unset = UNSET
    requirements: list[MarketplacePublicListingRequirementsItem] | Unset = UNSET
    published_at: datetime.datetime | None | Unset = UNSET
    inclusion_items: list[MarketplaceInclusionItem] | Unset = UNSET
    inclusion_revision: int | Unset = UNSET
    description: str | Unset = UNSET
    faqs: list[MarketplaceFaq] | Unset = UNSET
    hosted_with_zinn: MarketplacePublicListingHostedWithZinn | Unset = UNSET
    verified_traffic: MarketplaceVerifiedTraffic | Unset = UNSET
    verified_revenue: MarketplaceVerifiedRevenue | Unset = UNSET
    verified_badge: MarketplaceVerifiedBadgeType0 | None | Unset = UNSET
    multiple: MarketplaceListingMultipleType0 | None | Unset = UNSET
    under_offer: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.marketplace_listing_multiple_type_0 import MarketplaceListingMultipleType0  # noqa: PLC0415
        from ..models.marketplace_public_listing_guarantee_type_0 import MarketplacePublicListingGuaranteeType0  # noqa: PLC0415
        from ..models.marketplace_verified_badge_type_0 import MarketplaceVerifiedBadgeType0  # noqa: PLC0415

        id = str(self.id)

        slug = self.slug

        title = self.title

        summary = self.summary

        marketplace_key = self.marketplace_key

        listing_type_key = self.listing_type_key

        schema_version = self.schema_version

        vendor_display_name = self.vendor_display_name

        price_minor = self.price_minor

        price_max_minor = self.price_max_minor

        currency = self.currency

        sales_count = self.sales_count

        fields = []
        for fields_item_data in self.fields:
            fields_item = fields_item_data.to_dict()
            fields.append(fields_item)

        packages = []
        for packages_item_data in self.packages:
            packages_item = packages_item_data.to_dict()
            packages.append(packages_item)

        source_locale = self.source_locale

        copy_locale = self.copy_locale

        images: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = []
            for images_item_data in self.images:
                images_item = images_item_data.to_dict()
                images.append(images_item)

        storefront_layout: str | Unset = UNSET
        if not isinstance(self.storefront_layout, Unset):
            storefront_layout = self.storefront_layout.value

        category_path: None | str | Unset
        if isinstance(self.category_path, Unset):
            category_path = UNSET
        else:
            category_path = self.category_path

        first_party = self.first_party

        guarantee: dict[str, Any] | None | Unset
        if isinstance(self.guarantee, Unset):
            guarantee = UNSET
        elif isinstance(self.guarantee, MarketplacePublicListingGuaranteeType0):
            guarantee = self.guarantee.to_dict()
        else:
            guarantee = self.guarantee

        has_reveal = self.has_reveal

        requirements: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.requirements, Unset):
            requirements = []
            for requirements_item_data in self.requirements:
                requirements_item = requirements_item_data.to_dict()
                requirements.append(requirements_item)

        published_at: None | str | Unset
        if isinstance(self.published_at, Unset):
            published_at = UNSET
        elif isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        inclusion_items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.inclusion_items, Unset):
            inclusion_items = []
            for inclusion_items_item_data in self.inclusion_items:
                inclusion_items_item = inclusion_items_item_data.to_dict()
                inclusion_items.append(inclusion_items_item)

        inclusion_revision = self.inclusion_revision

        description = self.description

        faqs: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.faqs, Unset):
            faqs = []
            for faqs_item_data in self.faqs:
                faqs_item = faqs_item_data.to_dict()
                faqs.append(faqs_item)

        hosted_with_zinn: str | Unset = UNSET
        if not isinstance(self.hosted_with_zinn, Unset):
            hosted_with_zinn = self.hosted_with_zinn.value

        verified_traffic: dict[str, Any] | Unset = UNSET
        if not isinstance(self.verified_traffic, Unset):
            verified_traffic = self.verified_traffic.to_dict()

        verified_revenue: dict[str, Any] | Unset = UNSET
        if not isinstance(self.verified_revenue, Unset):
            verified_revenue = self.verified_revenue.to_dict()

        verified_badge: dict[str, Any] | None | Unset
        if isinstance(self.verified_badge, Unset):
            verified_badge = UNSET
        elif isinstance(self.verified_badge, MarketplaceVerifiedBadgeType0):
            verified_badge = self.verified_badge.to_dict()
        else:
            verified_badge = self.verified_badge

        multiple: dict[str, Any] | None | Unset
        if isinstance(self.multiple, Unset):
            multiple = UNSET
        elif isinstance(self.multiple, MarketplaceListingMultipleType0):
            multiple = self.multiple.to_dict()
        else:
            multiple = self.multiple

        under_offer = self.under_offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "title": title,
                "summary": summary,
                "marketplace_key": marketplace_key,
                "listing_type_key": listing_type_key,
                "schema_version": schema_version,
                "vendor_display_name": vendor_display_name,
                "price_minor": price_minor,
                "price_max_minor": price_max_minor,
                "currency": currency,
                "sales_count": sales_count,
                "fields": fields,
                "packages": packages,
            }
        )
        if source_locale is not UNSET:
            field_dict["source_locale"] = source_locale
        if copy_locale is not UNSET:
            field_dict["copy_locale"] = copy_locale
        if images is not UNSET:
            field_dict["images"] = images
        if storefront_layout is not UNSET:
            field_dict["storefront_layout"] = storefront_layout
        if category_path is not UNSET:
            field_dict["category_path"] = category_path
        if first_party is not UNSET:
            field_dict["first_party"] = first_party
        if guarantee is not UNSET:
            field_dict["guarantee"] = guarantee
        if has_reveal is not UNSET:
            field_dict["has_reveal"] = has_reveal
        if requirements is not UNSET:
            field_dict["requirements"] = requirements
        if published_at is not UNSET:
            field_dict["published_at"] = published_at
        if inclusion_items is not UNSET:
            field_dict["inclusion_items"] = inclusion_items
        if inclusion_revision is not UNSET:
            field_dict["inclusion_revision"] = inclusion_revision
        if description is not UNSET:
            field_dict["description"] = description
        if faqs is not UNSET:
            field_dict["faqs"] = faqs
        if hosted_with_zinn is not UNSET:
            field_dict["hosted_with_zinn"] = hosted_with_zinn
        if verified_traffic is not UNSET:
            field_dict["verified_traffic"] = verified_traffic
        if verified_revenue is not UNSET:
            field_dict["verified_revenue"] = verified_revenue
        if verified_badge is not UNSET:
            field_dict["verified_badge"] = verified_badge
        if multiple is not UNSET:
            field_dict["multiple"] = multiple
        if under_offer is not UNSET:
            field_dict["under_offer"] = under_offer

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_faq import MarketplaceFaq  # noqa: PLC0415
        from ..models.marketplace_image import MarketplaceImage  # noqa: PLC0415
        from ..models.marketplace_inclusion_item import MarketplaceInclusionItem  # noqa: PLC0415
        from ..models.marketplace_listing_multiple_type_0 import MarketplaceListingMultipleType0  # noqa: PLC0415
        from ..models.marketplace_package import MarketplacePackage  # noqa: PLC0415
        from ..models.marketplace_public_field import MarketplacePublicField  # noqa: PLC0415
        from ..models.marketplace_public_listing_guarantee_type_0 import MarketplacePublicListingGuaranteeType0  # noqa: PLC0415
        from ..models.marketplace_public_listing_requirements_item import MarketplacePublicListingRequirementsItem  # noqa: PLC0415
        from ..models.marketplace_verified_badge_type_0 import MarketplaceVerifiedBadgeType0  # noqa: PLC0415
        from ..models.marketplace_verified_revenue import MarketplaceVerifiedRevenue  # noqa: PLC0415
        from ..models.marketplace_verified_traffic import MarketplaceVerifiedTraffic  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        title = d.pop("title")

        summary = d.pop("summary")

        marketplace_key = d.pop("marketplace_key")

        listing_type_key = d.pop("listing_type_key")

        schema_version = d.pop("schema_version")

        vendor_display_name = d.pop("vendor_display_name")

        price_minor = d.pop("price_minor")

        price_max_minor = d.pop("price_max_minor")

        currency = d.pop("currency")

        sales_count = d.pop("sales_count")

        fields = []
        _fields = d.pop("fields")
        for fields_item_data in _fields:
            fields_item = MarketplacePublicField.from_dict(fields_item_data)

            fields.append(fields_item)

        packages = []
        _packages = d.pop("packages")
        for packages_item_data in _packages:
            packages_item = MarketplacePackage.from_dict(packages_item_data)

            packages.append(packages_item)

        source_locale = d.pop("source_locale", UNSET)

        copy_locale = d.pop("copy_locale", UNSET)

        _images = d.pop("images", UNSET)
        images: list[MarketplaceImage] | Unset = UNSET
        if _images is not UNSET:
            images = []
            for images_item_data in _images:
                images_item = MarketplaceImage.from_dict(images_item_data)

                images.append(images_item)

        _storefront_layout = d.pop("storefront_layout", UNSET)
        storefront_layout: MarketplaceStorefrontLayout | Unset
        if isinstance(_storefront_layout, Unset):
            storefront_layout = UNSET
        else:
            storefront_layout = MarketplaceStorefrontLayout(_storefront_layout)

        def _parse_category_path(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        category_path = _parse_category_path(d.pop("category_path", UNSET))

        first_party = d.pop("first_party", UNSET)

        def _parse_guarantee(data: object) -> MarketplacePublicListingGuaranteeType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                guarantee_type_0 = MarketplacePublicListingGuaranteeType0.from_dict(data)

                return guarantee_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplacePublicListingGuaranteeType0 | None | Unset, data)

        guarantee = _parse_guarantee(d.pop("guarantee", UNSET))

        has_reveal = d.pop("has_reveal", UNSET)

        _requirements = d.pop("requirements", UNSET)
        requirements: list[MarketplacePublicListingRequirementsItem] | Unset = UNSET
        if _requirements is not UNSET:
            requirements = []
            for requirements_item_data in _requirements:
                requirements_item = MarketplacePublicListingRequirementsItem.from_dict(requirements_item_data)

                requirements.append(requirements_item)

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

        _inclusion_items = d.pop("inclusion_items", UNSET)
        inclusion_items: list[MarketplaceInclusionItem] | Unset = UNSET
        if _inclusion_items is not UNSET:
            inclusion_items = []
            for inclusion_items_item_data in _inclusion_items:
                inclusion_items_item = MarketplaceInclusionItem.from_dict(inclusion_items_item_data)

                inclusion_items.append(inclusion_items_item)

        inclusion_revision = d.pop("inclusion_revision", UNSET)

        description = d.pop("description", UNSET)

        _faqs = d.pop("faqs", UNSET)
        faqs: list[MarketplaceFaq] | Unset = UNSET
        if _faqs is not UNSET:
            faqs = []
            for faqs_item_data in _faqs:
                faqs_item = MarketplaceFaq.from_dict(faqs_item_data)

                faqs.append(faqs_item)

        _hosted_with_zinn = d.pop("hosted_with_zinn", UNSET)
        hosted_with_zinn: MarketplacePublicListingHostedWithZinn | Unset
        if isinstance(_hosted_with_zinn, Unset):
            hosted_with_zinn = UNSET
        else:
            hosted_with_zinn = MarketplacePublicListingHostedWithZinn(_hosted_with_zinn)

        _verified_traffic = d.pop("verified_traffic", UNSET)
        verified_traffic: MarketplaceVerifiedTraffic | Unset
        if isinstance(_verified_traffic, Unset):
            verified_traffic = UNSET
        else:
            verified_traffic = MarketplaceVerifiedTraffic.from_dict(_verified_traffic)

        _verified_revenue = d.pop("verified_revenue", UNSET)
        verified_revenue: MarketplaceVerifiedRevenue | Unset
        if isinstance(_verified_revenue, Unset):
            verified_revenue = UNSET
        else:
            verified_revenue = MarketplaceVerifiedRevenue.from_dict(_verified_revenue)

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

        def _parse_multiple(data: object) -> MarketplaceListingMultipleType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_marketplace_listing_multiple_type_0 = MarketplaceListingMultipleType0.from_dict(data)

                return componentsschemas_marketplace_listing_multiple_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MarketplaceListingMultipleType0 | None | Unset, data)

        multiple = _parse_multiple(d.pop("multiple", UNSET))

        under_offer = d.pop("under_offer", UNSET)

        marketplace_public_listing = cls(
            id=id,
            slug=slug,
            title=title,
            summary=summary,
            marketplace_key=marketplace_key,
            listing_type_key=listing_type_key,
            schema_version=schema_version,
            vendor_display_name=vendor_display_name,
            price_minor=price_minor,
            price_max_minor=price_max_minor,
            currency=currency,
            sales_count=sales_count,
            fields=fields,
            packages=packages,
            source_locale=source_locale,
            copy_locale=copy_locale,
            images=images,
            storefront_layout=storefront_layout,
            category_path=category_path,
            first_party=first_party,
            guarantee=guarantee,
            has_reveal=has_reveal,
            requirements=requirements,
            published_at=published_at,
            inclusion_items=inclusion_items,
            inclusion_revision=inclusion_revision,
            description=description,
            faqs=faqs,
            hosted_with_zinn=hosted_with_zinn,
            verified_traffic=verified_traffic,
            verified_revenue=verified_revenue,
            verified_badge=verified_badge,
            multiple=multiple,
            under_offer=under_offer,
        )

        marketplace_public_listing.additional_properties = d
        return marketplace_public_listing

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
