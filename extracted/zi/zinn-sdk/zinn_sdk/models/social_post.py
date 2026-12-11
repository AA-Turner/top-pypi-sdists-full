from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_post_approval_state import SocialPostApprovalState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_calendar_item import SocialCalendarItem


T = TypeVar("T", bound="SocialPost")


@_attrs_define
class SocialPost:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        source (str):
        body (str):
        link (str):
        timezone (str):
        media_ids (list[UUID]):
        approval_state (SocialPostApprovalState):
        variants (list[SocialCalendarItem]):
        created_at (datetime.datetime | Unset):
    """

    id: UUID
    org_id: UUID
    source: str
    body: str
    link: str
    timezone: str
    media_ids: list[UUID]
    approval_state: SocialPostApprovalState
    variants: list[SocialCalendarItem]
    created_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        source = self.source

        body = self.body

        link = self.link

        timezone = self.timezone

        media_ids = []
        for media_ids_item_data in self.media_ids:
            media_ids_item = str(media_ids_item_data)
            media_ids.append(media_ids_item)

        approval_state = self.approval_state.value

        variants = []
        for variants_item_data in self.variants:
            variants_item = variants_item_data.to_dict()
            variants.append(variants_item)

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "source": source,
                "body": body,
                "link": link,
                "timezone": timezone,
                "media_ids": media_ids,
                "approval_state": approval_state,
                "variants": variants,
            }
        )
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_calendar_item import SocialCalendarItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        source = d.pop("source")

        body = d.pop("body")

        link = d.pop("link")

        timezone = d.pop("timezone")

        media_ids = []
        _media_ids = d.pop("media_ids")
        for media_ids_item_data in _media_ids:
            media_ids_item = UUID(media_ids_item_data)

            media_ids.append(media_ids_item)

        approval_state = SocialPostApprovalState(d.pop("approval_state"))

        variants = []
        _variants = d.pop("variants")
        for variants_item_data in _variants:
            variants_item = SocialCalendarItem.from_dict(variants_item_data)

            variants.append(variants_item)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        social_post = cls(
            id=id,
            org_id=org_id,
            source=source,
            body=body,
            link=link,
            timezone=timezone,
            media_ids=media_ids,
            approval_state=approval_state,
            variants=variants,
            created_at=created_at,
        )

        social_post.additional_properties = d
        return social_post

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
