from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_data_room_document import MarketplaceDataRoomDocument


T = TypeVar("T", bound="ListMarketplaceListingDataRoomDocumentsResponse200")


@_attrs_define
class ListMarketplaceListingDataRoomDocumentsResponse200:
    """
    Attributes:
        storage_ready (bool):
        max_bytes (int):
        allowed_types (list[str]):
        documents (list[MarketplaceDataRoomDocument]):
    """

    storage_ready: bool
    max_bytes: int
    allowed_types: list[str]
    documents: list[MarketplaceDataRoomDocument]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        storage_ready = self.storage_ready

        max_bytes = self.max_bytes

        allowed_types = self.allowed_types

        documents = []
        for documents_item_data in self.documents:
            documents_item = documents_item_data.to_dict()
            documents.append(documents_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "storage_ready": storage_ready,
                "max_bytes": max_bytes,
                "allowed_types": allowed_types,
                "documents": documents,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_data_room_document import MarketplaceDataRoomDocument  # noqa: PLC0415

        d = dict(src_dict)
        storage_ready = d.pop("storage_ready")

        max_bytes = d.pop("max_bytes")

        allowed_types = cast(list[str], d.pop("allowed_types"))

        documents = []
        _documents = d.pop("documents")
        for documents_item_data in _documents:
            documents_item = MarketplaceDataRoomDocument.from_dict(documents_item_data)

            documents.append(documents_item)

        list_marketplace_listing_data_room_documents_response_200 = cls(
            storage_ready=storage_ready,
            max_bytes=max_bytes,
            allowed_types=allowed_types,
            documents=documents,
        )

        list_marketplace_listing_data_room_documents_response_200.additional_properties = d
        return list_marketplace_listing_data_room_documents_response_200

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
