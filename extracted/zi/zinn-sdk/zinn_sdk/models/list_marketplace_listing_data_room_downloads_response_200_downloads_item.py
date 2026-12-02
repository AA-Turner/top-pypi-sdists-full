from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ListMarketplaceListingDataRoomDownloadsResponse200DownloadsItem")


@_attrs_define
class ListMarketplaceListingDataRoomDownloadsResponse200DownloadsItem:
    """
    Attributes:
        document_id (None | UUID): null once the seller removed the document; the download record is kept.
        document_title (str):
        buyer_org_id (UUID):
        user_name (str):
        watermark (str):
        at (datetime.datetime):
    """

    document_id: None | UUID
    document_title: str
    buyer_org_id: UUID
    user_name: str
    watermark: str
    at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        document_id: None | str
        if isinstance(self.document_id, UUID):
            document_id = str(self.document_id)
        else:
            document_id = self.document_id

        document_title = self.document_title

        buyer_org_id = str(self.buyer_org_id)

        user_name = self.user_name

        watermark = self.watermark

        at = self.at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "document_id": document_id,
                "document_title": document_title,
                "buyer_org_id": buyer_org_id,
                "user_name": user_name,
                "watermark": watermark,
                "at": at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

        def _parse_document_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                document_id_type_0 = UUID(data)

                return document_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        document_id = _parse_document_id(d.pop("document_id"))

        document_title = d.pop("document_title")

        buyer_org_id = UUID(d.pop("buyer_org_id"))

        user_name = d.pop("user_name")

        watermark = d.pop("watermark")

        at = datetime.datetime.fromisoformat(d.pop("at"))

        list_marketplace_listing_data_room_downloads_response_200_downloads_item = cls(
            document_id=document_id,
            document_title=document_title,
            buyer_org_id=buyer_org_id,
            user_name=user_name,
            watermark=watermark,
            at=at,
        )

        list_marketplace_listing_data_room_downloads_response_200_downloads_item.additional_properties = d
        return list_marketplace_listing_data_room_downloads_response_200_downloads_item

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
