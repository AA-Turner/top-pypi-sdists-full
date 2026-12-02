from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_data_room_document_content_type import MarketplaceDataRoomDocumentContentType
from ..models.marketplace_data_room_document_state import MarketplaceDataRoomDocumentState
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceDataRoomDocument")


@_attrs_define
class MarketplaceDataRoomDocument:
    """s1014 L69 (docs/1068 §7) — one data-room document. `title` is the seller's words (Class B), `filename` Class A.
    `state`, `review_reason` and `reviewed_at` are shown to the seller and staff only.

        Attributes:
            id (UUID):
            title (str):
            filename (str):
            content_type (MarketplaceDataRoomDocumentContentType):
            size_bytes (int):
            created_at (datetime.datetime):
            state (MarketplaceDataRoomDocumentState | Unset):
            review_reason (str | Unset):
            reviewed_at (datetime.datetime | None | Unset):
            reviewed_by (str | Unset): Staff only.
            listing_id (UUID | Unset): Staff only.
            org_id (UUID | Unset): Staff only — the seller org.
    """

    id: UUID
    title: str
    filename: str
    content_type: MarketplaceDataRoomDocumentContentType
    size_bytes: int
    created_at: datetime.datetime
    state: MarketplaceDataRoomDocumentState | Unset = UNSET
    review_reason: str | Unset = UNSET
    reviewed_at: datetime.datetime | None | Unset = UNSET
    reviewed_by: str | Unset = UNSET
    listing_id: UUID | Unset = UNSET
    org_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        title = self.title

        filename = self.filename

        content_type = self.content_type.value

        size_bytes = self.size_bytes

        created_at = self.created_at.isoformat()

        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        review_reason = self.review_reason

        reviewed_at: None | str | Unset
        if isinstance(self.reviewed_at, Unset):
            reviewed_at = UNSET
        elif isinstance(self.reviewed_at, datetime.datetime):
            reviewed_at = self.reviewed_at.isoformat()
        else:
            reviewed_at = self.reviewed_at

        reviewed_by = self.reviewed_by

        listing_id: str | Unset = UNSET
        if not isinstance(self.listing_id, Unset):
            listing_id = str(self.listing_id)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "title": title,
                "filename": filename,
                "content_type": content_type,
                "size_bytes": size_bytes,
                "created_at": created_at,
            }
        )
        if state is not UNSET:
            field_dict["state"] = state
        if review_reason is not UNSET:
            field_dict["review_reason"] = review_reason
        if reviewed_at is not UNSET:
            field_dict["reviewed_at"] = reviewed_at
        if reviewed_by is not UNSET:
            field_dict["reviewed_by"] = reviewed_by
        if listing_id is not UNSET:
            field_dict["listing_id"] = listing_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        title = d.pop("title")

        filename = d.pop("filename")

        content_type = MarketplaceDataRoomDocumentContentType(d.pop("content_type"))

        size_bytes = d.pop("size_bytes")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        _state = d.pop("state", UNSET)
        state: MarketplaceDataRoomDocumentState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = MarketplaceDataRoomDocumentState(_state)

        review_reason = d.pop("review_reason", UNSET)

        def _parse_reviewed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reviewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return reviewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        reviewed_at = _parse_reviewed_at(d.pop("reviewed_at", UNSET))

        reviewed_by = d.pop("reviewed_by", UNSET)

        _listing_id = d.pop("listing_id", UNSET)
        listing_id: UUID | Unset
        if isinstance(_listing_id, Unset):
            listing_id = UNSET
        else:
            listing_id = UUID(_listing_id)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        marketplace_data_room_document = cls(
            id=id,
            title=title,
            filename=filename,
            content_type=content_type,
            size_bytes=size_bytes,
            created_at=created_at,
            state=state,
            review_reason=review_reason,
            reviewed_at=reviewed_at,
            reviewed_by=reviewed_by,
            listing_id=listing_id,
            org_id=org_id,
        )

        marketplace_data_room_document.additional_properties = d
        return marketplace_data_room_document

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
