from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.upsert_synced_listing_body_kind import UpsertSyncedListingBodyKind
from ..models.upsert_synced_listing_body_status import UpsertSyncedListingBodyStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.upsert_synced_listing_body_images_item import UpsertSyncedListingBodyImagesItem
    from ..models.upsert_synced_listing_body_price import UpsertSyncedListingBodyPrice
    from ..models.upsert_synced_listing_body_site import UpsertSyncedListingBodySite


T = TypeVar("T", bound="UpsertSyncedListingBody")


@_attrs_define
class UpsertSyncedListingBody:
    """
    Attributes:
        origin (str):
        origin_id (str):
        origin_version (int):
        status (UpsertSyncedListingBodyStatus):
        kind (UpsertSyncedListingBodyKind):
        vertical (str):
        title (str):
        price (UpsertSyncedListingBodyPrice):
        origin_url (str | Unset):
        description (str | Unset):
        domain_sha256 (str | Unset):
        url_hidden_until_nda (bool | Unset):
        consent_listed_both_at (datetime.datetime | None | Unset):
        site (UpsertSyncedListingBodySite | Unset):
        images (list[UpsertSyncedListingBodyImagesItem] | Unset):
    """

    origin: str
    origin_id: str
    origin_version: int
    status: UpsertSyncedListingBodyStatus
    kind: UpsertSyncedListingBodyKind
    vertical: str
    title: str
    price: UpsertSyncedListingBodyPrice
    origin_url: str | Unset = UNSET
    description: str | Unset = UNSET
    domain_sha256: str | Unset = UNSET
    url_hidden_until_nda: bool | Unset = UNSET
    consent_listed_both_at: datetime.datetime | None | Unset = UNSET
    site: UpsertSyncedListingBodySite | Unset = UNSET
    images: list[UpsertSyncedListingBodyImagesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        origin = self.origin

        origin_id = self.origin_id

        origin_version = self.origin_version

        status = self.status.value

        kind = self.kind.value

        vertical = self.vertical

        title = self.title

        price = self.price.to_dict()

        origin_url = self.origin_url

        description = self.description

        domain_sha256 = self.domain_sha256

        url_hidden_until_nda = self.url_hidden_until_nda

        consent_listed_both_at: None | str | Unset
        if isinstance(self.consent_listed_both_at, Unset):
            consent_listed_both_at = UNSET
        elif isinstance(self.consent_listed_both_at, datetime.datetime):
            consent_listed_both_at = self.consent_listed_both_at.isoformat()
        else:
            consent_listed_both_at = self.consent_listed_both_at

        site: dict[str, Any] | Unset = UNSET
        if not isinstance(self.site, Unset):
            site = self.site.to_dict()

        images: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.images, Unset):
            images = []
            for images_item_data in self.images:
                images_item = images_item_data.to_dict()
                images.append(images_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "origin": origin,
                "origin_id": origin_id,
                "origin_version": origin_version,
                "status": status,
                "kind": kind,
                "vertical": vertical,
                "title": title,
                "price": price,
            }
        )
        if origin_url is not UNSET:
            field_dict["origin_url"] = origin_url
        if description is not UNSET:
            field_dict["description"] = description
        if domain_sha256 is not UNSET:
            field_dict["domain_sha256"] = domain_sha256
        if url_hidden_until_nda is not UNSET:
            field_dict["url_hidden_until_nda"] = url_hidden_until_nda
        if consent_listed_both_at is not UNSET:
            field_dict["consent_listed_both_at"] = consent_listed_both_at
        if site is not UNSET:
            field_dict["site"] = site
        if images is not UNSET:
            field_dict["images"] = images

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.upsert_synced_listing_body_images_item import UpsertSyncedListingBodyImagesItem  # noqa: PLC0415
        from ..models.upsert_synced_listing_body_price import UpsertSyncedListingBodyPrice  # noqa: PLC0415
        from ..models.upsert_synced_listing_body_site import UpsertSyncedListingBodySite  # noqa: PLC0415

        d = dict(src_dict)
        origin = d.pop("origin")

        origin_id = d.pop("origin_id")

        origin_version = d.pop("origin_version")

        status = UpsertSyncedListingBodyStatus(d.pop("status"))

        kind = UpsertSyncedListingBodyKind(d.pop("kind"))

        vertical = d.pop("vertical")

        title = d.pop("title")

        price = UpsertSyncedListingBodyPrice.from_dict(d.pop("price"))

        origin_url = d.pop("origin_url", UNSET)

        description = d.pop("description", UNSET)

        domain_sha256 = d.pop("domain_sha256", UNSET)

        url_hidden_until_nda = d.pop("url_hidden_until_nda", UNSET)

        def _parse_consent_listed_both_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                consent_listed_both_at_type_0 = datetime.datetime.fromisoformat(data)

                return consent_listed_both_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        consent_listed_both_at = _parse_consent_listed_both_at(d.pop("consent_listed_both_at", UNSET))

        _site = d.pop("site", UNSET)
        site: UpsertSyncedListingBodySite | Unset
        if isinstance(_site, Unset):
            site = UNSET
        else:
            site = UpsertSyncedListingBodySite.from_dict(_site)

        _images = d.pop("images", UNSET)
        images: list[UpsertSyncedListingBodyImagesItem] | Unset = UNSET
        if _images is not UNSET:
            images = []
            for images_item_data in _images:
                images_item = UpsertSyncedListingBodyImagesItem.from_dict(images_item_data)

                images.append(images_item)

        upsert_synced_listing_body = cls(
            origin=origin,
            origin_id=origin_id,
            origin_version=origin_version,
            status=status,
            kind=kind,
            vertical=vertical,
            title=title,
            price=price,
            origin_url=origin_url,
            description=description,
            domain_sha256=domain_sha256,
            url_hidden_until_nda=url_hidden_until_nda,
            consent_listed_both_at=consent_listed_both_at,
            site=site,
            images=images,
        )

        upsert_synced_listing_body.additional_properties = d
        return upsert_synced_listing_body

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
