from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_sync_changes_response_200_items_item_document_type_0 import (
        ListSyncChangesResponse200ItemsItemDocumentType0,
    )


T = TypeVar("T", bound="ListSyncChangesResponse200ItemsItem")


@_attrs_define
class ListSyncChangesResponse200ItemsItem:
    """
    Attributes:
        sync_seq (int):
        id (str):
        origin_version (int):
        tombstone (bool):
        document (ListSyncChangesResponse200ItemsItemDocumentType0 | None | Unset):
    """

    sync_seq: int
    id: str
    origin_version: int
    tombstone: bool
    document: ListSyncChangesResponse200ItemsItemDocumentType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.list_sync_changes_response_200_items_item_document_type_0 import (
            ListSyncChangesResponse200ItemsItemDocumentType0,  # noqa: PLC0415
        )

        sync_seq = self.sync_seq

        id = self.id

        origin_version = self.origin_version

        tombstone = self.tombstone

        document: dict[str, Any] | None | Unset
        if isinstance(self.document, Unset):
            document = UNSET
        elif isinstance(self.document, ListSyncChangesResponse200ItemsItemDocumentType0):
            document = self.document.to_dict()
        else:
            document = self.document

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sync_seq": sync_seq,
                "id": id,
                "origin_version": origin_version,
                "tombstone": tombstone,
            }
        )
        if document is not UNSET:
            field_dict["document"] = document

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_sync_changes_response_200_items_item_document_type_0 import (
            ListSyncChangesResponse200ItemsItemDocumentType0,  # noqa: PLC0415
        )

        d = dict(src_dict)
        sync_seq = d.pop("sync_seq")

        id = d.pop("id")

        origin_version = d.pop("origin_version")

        tombstone = d.pop("tombstone")

        def _parse_document(data: object) -> ListSyncChangesResponse200ItemsItemDocumentType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                document_type_0 = ListSyncChangesResponse200ItemsItemDocumentType0.from_dict(data)

                return document_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ListSyncChangesResponse200ItemsItemDocumentType0 | None | Unset, data)

        document = _parse_document(d.pop("document", UNSET))

        list_sync_changes_response_200_items_item = cls(
            sync_seq=sync_seq,
            id=id,
            origin_version=origin_version,
            tombstone=tombstone,
            document=document,
        )

        list_sync_changes_response_200_items_item.additional_properties = d
        return list_sync_changes_response_200_items_item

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
