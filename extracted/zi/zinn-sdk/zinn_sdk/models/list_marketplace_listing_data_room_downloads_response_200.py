from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_marketplace_listing_data_room_downloads_response_200_downloads_item import (
        ListMarketplaceListingDataRoomDownloadsResponse200DownloadsItem,
    )


T = TypeVar("T", bound="ListMarketplaceListingDataRoomDownloadsResponse200")


@_attrs_define
class ListMarketplaceListingDataRoomDownloadsResponse200:
    """
    Attributes:
        downloads (list[ListMarketplaceListingDataRoomDownloadsResponse200DownloadsItem]):
    """

    downloads: list[ListMarketplaceListingDataRoomDownloadsResponse200DownloadsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        downloads = []
        for downloads_item_data in self.downloads:
            downloads_item = downloads_item_data.to_dict()
            downloads.append(downloads_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "downloads": downloads,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_marketplace_listing_data_room_downloads_response_200_downloads_item import (
            ListMarketplaceListingDataRoomDownloadsResponse200DownloadsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        downloads = []
        _downloads = d.pop("downloads")
        for downloads_item_data in _downloads:
            downloads_item = ListMarketplaceListingDataRoomDownloadsResponse200DownloadsItem.from_dict(
                downloads_item_data
            )

            downloads.append(downloads_item)

        list_marketplace_listing_data_room_downloads_response_200 = cls(
            downloads=downloads,
        )

        list_marketplace_listing_data_room_downloads_response_200.additional_properties = d
        return list_marketplace_listing_data_room_downloads_response_200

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
