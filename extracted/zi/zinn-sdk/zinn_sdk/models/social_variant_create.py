from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialVariantCreate")


@_attrs_define
class SocialVariantCreate:
    """
    Attributes:
        connection_id (UUID):
        text (str | Unset): This channel's copy. Empty uses the post body.
        first_comment (str | Unset):
        scheduled_at (datetime.datetime | None | Unset):
        media_ids (list[UUID] | Unset):
    """

    connection_id: UUID
    text: str | Unset = UNSET
    first_comment: str | Unset = UNSET
    scheduled_at: datetime.datetime | None | Unset = UNSET
    media_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        text = self.text

        first_comment = self.first_comment

        scheduled_at: None | str | Unset
        if isinstance(self.scheduled_at, Unset):
            scheduled_at = UNSET
        elif isinstance(self.scheduled_at, datetime.datetime):
            scheduled_at = self.scheduled_at.isoformat()
        else:
            scheduled_at = self.scheduled_at

        media_ids: list[str] | Unset = UNSET
        if not isinstance(self.media_ids, Unset):
            media_ids = []
            for media_ids_item_data in self.media_ids:
                media_ids_item = str(media_ids_item_data)
                media_ids.append(media_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
            }
        )
        if text is not UNSET:
            field_dict["text"] = text
        if first_comment is not UNSET:
            field_dict["first_comment"] = first_comment
        if scheduled_at is not UNSET:
            field_dict["scheduled_at"] = scheduled_at
        if media_ids is not UNSET:
            field_dict["media_ids"] = media_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        text = d.pop("text", UNSET)

        first_comment = d.pop("first_comment", UNSET)

        def _parse_scheduled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scheduled_at_type_0 = datetime.datetime.fromisoformat(data)

                return scheduled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        scheduled_at = _parse_scheduled_at(d.pop("scheduled_at", UNSET))

        _media_ids = d.pop("media_ids", UNSET)
        media_ids: list[UUID] | Unset = UNSET
        if _media_ids is not UNSET:
            media_ids = []
            for media_ids_item_data in _media_ids:
                media_ids_item = UUID(media_ids_item_data)

                media_ids.append(media_ids_item)

        social_variant_create = cls(
            connection_id=connection_id,
            text=text,
            first_comment=first_comment,
            scheduled_at=scheduled_at,
            media_ids=media_ids,
        )

        social_variant_create.additional_properties = d
        return social_variant_create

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
