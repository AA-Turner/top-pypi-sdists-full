from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_data_room_document import MarketplaceDataRoomDocument


T = TypeVar("T", bound="UploadMarketplaceListingDataRoomDocumentResponse201")


@_attrs_define
class UploadMarketplaceListingDataRoomDocumentResponse201:
    """
    Attributes:
        document (MarketplaceDataRoomDocument): s1014 L69 (docs/1068 §7) — one data-room document. `title` is the
            seller's words (Class B), `filename` Class A. `state`, `review_reason` and `reviewed_at` are shown to the seller
            and staff only.
    """

    document: MarketplaceDataRoomDocument
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        document = self.document.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "document": document,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_data_room_document import MarketplaceDataRoomDocument  # noqa: PLC0415

        d = dict(src_dict)
        document = MarketplaceDataRoomDocument.from_dict(d.pop("document"))

        upload_marketplace_listing_data_room_document_response_201 = cls(
            document=document,
        )

        upload_marketplace_listing_data_room_document_response_201.additional_properties = d
        return upload_marketplace_listing_data_room_document_response_201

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
