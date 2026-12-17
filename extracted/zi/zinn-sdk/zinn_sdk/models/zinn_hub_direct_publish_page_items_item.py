from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_hub_direct_publish_page_items_item_grey_niches_item import (
    ZinnHubDirectPublishPageItemsItemGreyNichesItem,
)
from ..models.zinn_hub_direct_publish_page_items_item_refused_niches_item import (
    ZinnHubDirectPublishPageItemsItemRefusedNichesItem,
)
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.zinn_hub_direct_publish_page_items_item_grey_price_type_0 import (
        ZinnHubDirectPublishPageItemsItemGreyPriceType0,
    )
    from ..models.zinn_hub_direct_publish_page_items_item_metrics import ZinnHubDirectPublishPageItemsItemMetrics
    from ..models.zinn_hub_direct_publish_page_items_item_price import ZinnHubDirectPublishPageItemsItemPrice


T = TypeVar("T", bound="ZinnHubDirectPublishPageItemsItem")


@_attrs_define
class ZinnHubDirectPublishPageItemsItem:
    """Masked (owner 2026-12-11): the real domain, the test post URL, the vendor contact, the access type and the vendor's
    payment mode never leave us; Zinn Hub® shows `listing_label`. The price is the buyer price (our cost +20%), never
    our cost.

        Attributes:
            publisher_uid (UUID):
            listing_label (str): "Zinn Digital® site <n>", stable per publisher.
            languages (list[str]):
            niches (list[str]):
            adult (bool):
            gambling (bool):
            metrics (ZinnHubDirectPublishPageItemsItemMetrics):
            verified_at (datetime.datetime | None):
            price (ZinnHubDirectPublishPageItemsItemPrice):
            turnaround_days (int):
            dofollow (bool):
            active (bool):
            updated_at (datetime.datetime):
            links_per_post (int | None | Unset): Links allowed in one post; null = not stated.
            mixed_targets (bool | None | Unset): Links may point at different sites; null = not stated.
            refused_niches (list[ZinnHubDirectPublishPageItemsItemRefusedNichesItem] | Unset): Niches the vendor refuses:
                never offer the listing for these, at search or checkout.
            grey_niches (list[ZinnHubDirectPublishPageItemsItemGreyNichesItem] | Unset): The grey-niche vocabulary (same on
                every item): the checkout asks the buyer whether the order is one of these.
            grey_price (None | Unset | ZinnHubDirectPublishPageItemsItemGreyPriceType0): The buyer price for a grey-niche
                order (vendor grey cost +25%, USD like `price`); null = no grey surcharge, a grey order pays `price`.
            replaces_listing (str | Unset): Present only when this direct listing replaces a Zinn Hub® house reseller
                listing (s<N>): Zinn Hub® pauses that listing when this one publishes (owner 12-14).
            replaces_domain (str | Unset): Present with replaces_listing: the domain of that house reseller listing, so Zinn
                Hub® can refuse a mismatch.
    """

    publisher_uid: UUID
    listing_label: str
    languages: list[str]
    niches: list[str]
    adult: bool
    gambling: bool
    metrics: ZinnHubDirectPublishPageItemsItemMetrics
    verified_at: datetime.datetime | None
    price: ZinnHubDirectPublishPageItemsItemPrice
    turnaround_days: int
    dofollow: bool
    active: bool
    updated_at: datetime.datetime
    links_per_post: int | None | Unset = UNSET
    mixed_targets: bool | None | Unset = UNSET
    refused_niches: list[ZinnHubDirectPublishPageItemsItemRefusedNichesItem] | Unset = UNSET
    grey_niches: list[ZinnHubDirectPublishPageItemsItemGreyNichesItem] | Unset = UNSET
    grey_price: None | Unset | ZinnHubDirectPublishPageItemsItemGreyPriceType0 = UNSET
    replaces_listing: str | Unset = UNSET
    replaces_domain: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.zinn_hub_direct_publish_page_items_item_grey_price_type_0 import (
            ZinnHubDirectPublishPageItemsItemGreyPriceType0,  # noqa: PLC0415
        )

        publisher_uid = str(self.publisher_uid)

        listing_label = self.listing_label

        languages = self.languages

        niches = self.niches

        adult = self.adult

        gambling = self.gambling

        metrics = self.metrics.to_dict()

        verified_at: None | str
        if isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        price = self.price.to_dict()

        turnaround_days = self.turnaround_days

        dofollow = self.dofollow

        active = self.active

        updated_at = self.updated_at.isoformat()

        links_per_post: int | None | Unset
        if isinstance(self.links_per_post, Unset):
            links_per_post = UNSET
        else:
            links_per_post = self.links_per_post

        mixed_targets: bool | None | Unset
        if isinstance(self.mixed_targets, Unset):
            mixed_targets = UNSET
        else:
            mixed_targets = self.mixed_targets

        refused_niches: list[str] | Unset = UNSET
        if not isinstance(self.refused_niches, Unset):
            refused_niches = []
            for refused_niches_item_data in self.refused_niches:
                refused_niches_item = refused_niches_item_data.value
                refused_niches.append(refused_niches_item)

        grey_niches: list[str] | Unset = UNSET
        if not isinstance(self.grey_niches, Unset):
            grey_niches = []
            for grey_niches_item_data in self.grey_niches:
                grey_niches_item = grey_niches_item_data.value
                grey_niches.append(grey_niches_item)

        grey_price: dict[str, Any] | None | Unset
        if isinstance(self.grey_price, Unset):
            grey_price = UNSET
        elif isinstance(self.grey_price, ZinnHubDirectPublishPageItemsItemGreyPriceType0):
            grey_price = self.grey_price.to_dict()
        else:
            grey_price = self.grey_price

        replaces_listing = self.replaces_listing

        replaces_domain = self.replaces_domain

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "publisher_uid": publisher_uid,
                "listing_label": listing_label,
                "languages": languages,
                "niches": niches,
                "adult": adult,
                "gambling": gambling,
                "metrics": metrics,
                "verified_at": verified_at,
                "price": price,
                "turnaround_days": turnaround_days,
                "dofollow": dofollow,
                "active": active,
                "updated_at": updated_at,
            }
        )
        if links_per_post is not UNSET:
            field_dict["links_per_post"] = links_per_post
        if mixed_targets is not UNSET:
            field_dict["mixed_targets"] = mixed_targets
        if refused_niches is not UNSET:
            field_dict["refused_niches"] = refused_niches
        if grey_niches is not UNSET:
            field_dict["grey_niches"] = grey_niches
        if grey_price is not UNSET:
            field_dict["grey_price"] = grey_price
        if replaces_listing is not UNSET:
            field_dict["replaces_listing"] = replaces_listing
        if replaces_domain is not UNSET:
            field_dict["replaces_domain"] = replaces_domain

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_hub_direct_publish_page_items_item_grey_price_type_0 import (
            ZinnHubDirectPublishPageItemsItemGreyPriceType0,  # noqa: PLC0415
        )
        from ..models.zinn_hub_direct_publish_page_items_item_metrics import ZinnHubDirectPublishPageItemsItemMetrics  # noqa: PLC0415
        from ..models.zinn_hub_direct_publish_page_items_item_price import ZinnHubDirectPublishPageItemsItemPrice  # noqa: PLC0415

        d = dict(src_dict)
        publisher_uid = UUID(d.pop("publisher_uid"))

        listing_label = d.pop("listing_label")

        languages = cast(list[str], d.pop("languages"))

        niches = cast(list[str], d.pop("niches"))

        adult = d.pop("adult")

        gambling = d.pop("gambling")

        metrics = ZinnHubDirectPublishPageItemsItemMetrics.from_dict(d.pop("metrics"))

        def _parse_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        verified_at = _parse_verified_at(d.pop("verified_at"))

        price = ZinnHubDirectPublishPageItemsItemPrice.from_dict(d.pop("price"))

        turnaround_days = d.pop("turnaround_days")

        dofollow = d.pop("dofollow")

        active = d.pop("active")

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        def _parse_links_per_post(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        links_per_post = _parse_links_per_post(d.pop("links_per_post", UNSET))

        def _parse_mixed_targets(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        mixed_targets = _parse_mixed_targets(d.pop("mixed_targets", UNSET))

        _refused_niches = d.pop("refused_niches", UNSET)
        refused_niches: list[ZinnHubDirectPublishPageItemsItemRefusedNichesItem] | Unset = UNSET
        if _refused_niches is not UNSET:
            refused_niches = []
            for refused_niches_item_data in _refused_niches:
                refused_niches_item = ZinnHubDirectPublishPageItemsItemRefusedNichesItem(refused_niches_item_data)

                refused_niches.append(refused_niches_item)

        _grey_niches = d.pop("grey_niches", UNSET)
        grey_niches: list[ZinnHubDirectPublishPageItemsItemGreyNichesItem] | Unset = UNSET
        if _grey_niches is not UNSET:
            grey_niches = []
            for grey_niches_item_data in _grey_niches:
                grey_niches_item = ZinnHubDirectPublishPageItemsItemGreyNichesItem(grey_niches_item_data)

                grey_niches.append(grey_niches_item)

        def _parse_grey_price(data: object) -> None | Unset | ZinnHubDirectPublishPageItemsItemGreyPriceType0:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                grey_price_type_0 = ZinnHubDirectPublishPageItemsItemGreyPriceType0.from_dict(data)

                return grey_price_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | ZinnHubDirectPublishPageItemsItemGreyPriceType0, data)

        grey_price = _parse_grey_price(d.pop("grey_price", UNSET))

        replaces_listing = d.pop("replaces_listing", UNSET)

        replaces_domain = d.pop("replaces_domain", UNSET)

        zinn_hub_direct_publish_page_items_item = cls(
            publisher_uid=publisher_uid,
            listing_label=listing_label,
            languages=languages,
            niches=niches,
            adult=adult,
            gambling=gambling,
            metrics=metrics,
            verified_at=verified_at,
            price=price,
            turnaround_days=turnaround_days,
            dofollow=dofollow,
            active=active,
            updated_at=updated_at,
            links_per_post=links_per_post,
            mixed_targets=mixed_targets,
            refused_niches=refused_niches,
            grey_niches=grey_niches,
            grey_price=grey_price,
            replaces_listing=replaces_listing,
            replaces_domain=replaces_domain,
        )

        zinn_hub_direct_publish_page_items_item.additional_properties = d
        return zinn_hub_direct_publish_page_items_item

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
