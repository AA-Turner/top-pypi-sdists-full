from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_listing_pack_directories_item_status import SeoListingPackDirectoriesItemStatus

T = TypeVar("T", bound="SeoListingPackDirectoriesItem")


@_attrs_define
class SeoListingPackDirectoriesItem:
    """
    Attributes:
        domain (str):
        status (SeoListingPackDirectoriesItemStatus):
        listing_url (None | str):
    """

    domain: str
    status: SeoListingPackDirectoriesItemStatus
    listing_url: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        status = self.status.value

        listing_url: None | str
        listing_url = self.listing_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "status": status,
                "listing_url": listing_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        status = SeoListingPackDirectoriesItemStatus(d.pop("status"))

        def _parse_listing_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        listing_url = _parse_listing_url(d.pop("listing_url"))

        seo_listing_pack_directories_item = cls(
            domain=domain,
            status=status,
            listing_url=listing_url,
        )

        seo_listing_pack_directories_item.additional_properties = d
        return seo_listing_pack_directories_item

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
