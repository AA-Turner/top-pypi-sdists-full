from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_listing_state import MarketplaceListingState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.marketplace_faq import MarketplaceFaq
    from ..models.marketplace_field_definition import MarketplaceFieldDefinition
    from ..models.marketplace_inclusion_item import MarketplaceInclusionItem
    from ..models.marketplace_listing_field_values import MarketplaceListingFieldValues
    from ..models.marketplace_package import MarketplacePackage


T = TypeVar("T", bound="MarketplaceListing")


@_attrs_define
class MarketplaceListing:
    """
    Attributes:
        id (UUID):
        vendor_id (UUID):
        marketplace_id (UUID):
        marketplace_key (str):
        listing_type_id (UUID):
        listing_type_key (str):
        schema_version (int): The version this listing's values were authored against. Stamped once, never moved — a
            later schema must not reinterpret an older listing.
        title (str):
        slug (str): Permanent once live. It is the public URL.
        summary (str):
        field_values (MarketplaceListingFieldValues): "`{key: {v, ver}}`" — uniform two keys, `ver: null` for a seller-
            declared value, so no consumer branches on key presence. ⛔ A `domain` value is NOT here — it is in the reveal
            table.
        state (MarketplaceListingState): ⛔ `archived`, never deleted. A listing that sold has public URLs, backlinks and
            an order behind it, and a 404 costs rankings that do not come back.
        price_minor (int):
        price_max_minor (int):
        currency (str):
        packages (list[MarketplacePackage]):
        category_id (None | Unset | UUID):
        field_schema (list[MarketplaceFieldDefinition] | Unset): Present on the detail read; the schema THIS listing is
            authored against.
        published_at (datetime.datetime | None | Unset):
        updated_at (datetime.datetime | Unset):
        inclusion_items (list[MarketplaceInclusionItem] | Unset): What comes with the asset, as the seller composed it.
            Rows carrying `zinn_asset` were added by the platform because the listing sells a site or domain hosted with us;
            a seller cannot remove, rename or reorder them.
        inclusion_revision (int | Unset): How many times the seller has revised the list since publishing.
        description (str | Unset): s1006 — the long description, PLAIN TEXT: paragraphs separated by a blank line, list
            lines starting `- `. Never HTML; it is rendered as text.
        faqs (list[MarketplaceFaq] | Unset): The listing's FAQ, shown on the page and as `FAQPage` structured data.
        zinn_site_id (None | Unset | UUID): The site on our hosting this listing sells, set by `listListingFromSite`
            only. When the listing sells, the site moves into the buyer's account automatically.
        zinn_domain_id (None | Unset | UUID): The domain in our account this listing sells, set by
            `listListingFromDomain` only.
    """

    id: UUID
    vendor_id: UUID
    marketplace_id: UUID
    marketplace_key: str
    listing_type_id: UUID
    listing_type_key: str
    schema_version: int
    title: str
    slug: str
    summary: str
    field_values: MarketplaceListingFieldValues
    state: MarketplaceListingState
    price_minor: int
    price_max_minor: int
    currency: str
    packages: list[MarketplacePackage]
    category_id: None | Unset | UUID = UNSET
    field_schema: list[MarketplaceFieldDefinition] | Unset = UNSET
    published_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    inclusion_items: list[MarketplaceInclusionItem] | Unset = UNSET
    inclusion_revision: int | Unset = UNSET
    description: str | Unset = UNSET
    faqs: list[MarketplaceFaq] | Unset = UNSET
    zinn_site_id: None | Unset | UUID = UNSET
    zinn_domain_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        vendor_id = str(self.vendor_id)

        marketplace_id = str(self.marketplace_id)

        marketplace_key = self.marketplace_key

        listing_type_id = str(self.listing_type_id)

        listing_type_key = self.listing_type_key

        schema_version = self.schema_version

        title = self.title

        slug = self.slug

        summary = self.summary

        field_values = self.field_values.to_dict()

        state = self.state.value

        price_minor = self.price_minor

        price_max_minor = self.price_max_minor

        currency = self.currency

        packages = []
        for packages_item_data in self.packages:
            packages_item = packages_item_data.to_dict()
            packages.append(packages_item)

        category_id: None | str | Unset
        if isinstance(self.category_id, Unset):
            category_id = UNSET
        elif isinstance(self.category_id, UUID):
            category_id = str(self.category_id)
        else:
            category_id = self.category_id

        field_schema: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.field_schema, Unset):
            field_schema = []
            for field_schema_item_data in self.field_schema:
                field_schema_item = field_schema_item_data.to_dict()
                field_schema.append(field_schema_item)

        published_at: None | str | Unset
        if isinstance(self.published_at, Unset):
            published_at = UNSET
        elif isinstance(self.published_at, datetime.datetime):
            published_at = self.published_at.isoformat()
        else:
            published_at = self.published_at

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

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

        zinn_site_id: None | str | Unset
        if isinstance(self.zinn_site_id, Unset):
            zinn_site_id = UNSET
        elif isinstance(self.zinn_site_id, UUID):
            zinn_site_id = str(self.zinn_site_id)
        else:
            zinn_site_id = self.zinn_site_id

        zinn_domain_id: None | str | Unset
        if isinstance(self.zinn_domain_id, Unset):
            zinn_domain_id = UNSET
        elif isinstance(self.zinn_domain_id, UUID):
            zinn_domain_id = str(self.zinn_domain_id)
        else:
            zinn_domain_id = self.zinn_domain_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "vendor_id": vendor_id,
                "marketplace_id": marketplace_id,
                "marketplace_key": marketplace_key,
                "listing_type_id": listing_type_id,
                "listing_type_key": listing_type_key,
                "schema_version": schema_version,
                "title": title,
                "slug": slug,
                "summary": summary,
                "field_values": field_values,
                "state": state,
                "price_minor": price_minor,
                "price_max_minor": price_max_minor,
                "currency": currency,
                "packages": packages,
            }
        )
        if category_id is not UNSET:
            field_dict["category_id"] = category_id
        if field_schema is not UNSET:
            field_dict["field_schema"] = field_schema
        if published_at is not UNSET:
            field_dict["published_at"] = published_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if inclusion_items is not UNSET:
            field_dict["inclusion_items"] = inclusion_items
        if inclusion_revision is not UNSET:
            field_dict["inclusion_revision"] = inclusion_revision
        if description is not UNSET:
            field_dict["description"] = description
        if faqs is not UNSET:
            field_dict["faqs"] = faqs
        if zinn_site_id is not UNSET:
            field_dict["zinn_site_id"] = zinn_site_id
        if zinn_domain_id is not UNSET:
            field_dict["zinn_domain_id"] = zinn_domain_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_faq import MarketplaceFaq  # noqa: PLC0415
        from ..models.marketplace_field_definition import MarketplaceFieldDefinition  # noqa: PLC0415
        from ..models.marketplace_inclusion_item import MarketplaceInclusionItem  # noqa: PLC0415
        from ..models.marketplace_listing_field_values import MarketplaceListingFieldValues  # noqa: PLC0415
        from ..models.marketplace_package import MarketplacePackage  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        vendor_id = UUID(d.pop("vendor_id"))

        marketplace_id = UUID(d.pop("marketplace_id"))

        marketplace_key = d.pop("marketplace_key")

        listing_type_id = UUID(d.pop("listing_type_id"))

        listing_type_key = d.pop("listing_type_key")

        schema_version = d.pop("schema_version")

        title = d.pop("title")

        slug = d.pop("slug")

        summary = d.pop("summary")

        field_values = MarketplaceListingFieldValues.from_dict(d.pop("field_values"))

        state = MarketplaceListingState(d.pop("state"))

        price_minor = d.pop("price_minor")

        price_max_minor = d.pop("price_max_minor")

        currency = d.pop("currency")

        packages = []
        _packages = d.pop("packages")
        for packages_item_data in _packages:
            packages_item = MarketplacePackage.from_dict(packages_item_data)

            packages.append(packages_item)

        def _parse_category_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                category_id_type_0 = UUID(data)

                return category_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        category_id = _parse_category_id(d.pop("category_id", UNSET))

        _field_schema = d.pop("field_schema", UNSET)
        field_schema: list[MarketplaceFieldDefinition] | Unset = UNSET
        if _field_schema is not UNSET:
            field_schema = []
            for field_schema_item_data in _field_schema:
                field_schema_item = MarketplaceFieldDefinition.from_dict(field_schema_item_data)

                field_schema.append(field_schema_item)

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

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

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

        def _parse_zinn_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                zinn_site_id_type_0 = UUID(data)

                return zinn_site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        zinn_site_id = _parse_zinn_site_id(d.pop("zinn_site_id", UNSET))

        def _parse_zinn_domain_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                zinn_domain_id_type_0 = UUID(data)

                return zinn_domain_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        zinn_domain_id = _parse_zinn_domain_id(d.pop("zinn_domain_id", UNSET))

        marketplace_listing = cls(
            id=id,
            vendor_id=vendor_id,
            marketplace_id=marketplace_id,
            marketplace_key=marketplace_key,
            listing_type_id=listing_type_id,
            listing_type_key=listing_type_key,
            schema_version=schema_version,
            title=title,
            slug=slug,
            summary=summary,
            field_values=field_values,
            state=state,
            price_minor=price_minor,
            price_max_minor=price_max_minor,
            currency=currency,
            packages=packages,
            category_id=category_id,
            field_schema=field_schema,
            published_at=published_at,
            updated_at=updated_at,
            inclusion_items=inclusion_items,
            inclusion_revision=inclusion_revision,
            description=description,
            faqs=faqs,
            zinn_site_id=zinn_site_id,
            zinn_domain_id=zinn_domain_id,
        )

        marketplace_listing.additional_properties = d
        return marketplace_listing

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
