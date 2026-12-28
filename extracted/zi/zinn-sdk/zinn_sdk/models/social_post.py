from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_post_approval_state import SocialPostApprovalState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_calendar_item import SocialCalendarItem
    from ..models.social_person_required import SocialPersonRequired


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
        person_required (SocialPersonRequired | Unset): Present when a YouTube post was saved but waits. YouTube asks
            for a person's approval of every video, so a post made by an API key, an AI agent, a feed or a webhook goes out
            only after someone signed in to the account approves it at `url`.
        created_at (datetime.datetime | Unset):
        category_id (None | Unset | UUID): The content category the post is filed in (row 5).
        recycle_count (int | Unset): How many times evergreen recycling has queued this post again.
        last_recycled_at (datetime.datetime | None | Unset):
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
    person_required: SocialPersonRequired | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    category_id: None | Unset | UUID = UNSET
    recycle_count: int | Unset = UNSET
    last_recycled_at: datetime.datetime | None | Unset = UNSET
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

        person_required: dict[str, Any] | Unset = UNSET
        if not isinstance(self.person_required, Unset):
            person_required = self.person_required.to_dict()

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        category_id: None | str | Unset
        if isinstance(self.category_id, Unset):
            category_id = UNSET
        elif isinstance(self.category_id, UUID):
            category_id = str(self.category_id)
        else:
            category_id = self.category_id

        recycle_count = self.recycle_count

        last_recycled_at: None | str | Unset
        if isinstance(self.last_recycled_at, Unset):
            last_recycled_at = UNSET
        elif isinstance(self.last_recycled_at, datetime.datetime):
            last_recycled_at = self.last_recycled_at.isoformat()
        else:
            last_recycled_at = self.last_recycled_at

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
        if person_required is not UNSET:
            field_dict["person_required"] = person_required
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if category_id is not UNSET:
            field_dict["category_id"] = category_id
        if recycle_count is not UNSET:
            field_dict["recycle_count"] = recycle_count
        if last_recycled_at is not UNSET:
            field_dict["last_recycled_at"] = last_recycled_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_calendar_item import SocialCalendarItem  # noqa: PLC0415
        from ..models.social_person_required import SocialPersonRequired  # noqa: PLC0415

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

        _person_required = d.pop("person_required", UNSET)
        person_required: SocialPersonRequired | Unset
        if isinstance(_person_required, Unset):
            person_required = UNSET
        else:
            person_required = SocialPersonRequired.from_dict(_person_required)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        def _parse_category_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                category_id_type_0 = UUID(data)

                return category_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        category_id = _parse_category_id(d.pop("category_id", UNSET))

        recycle_count = d.pop("recycle_count", UNSET)

        def _parse_last_recycled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_recycled_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_recycled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_recycled_at = _parse_last_recycled_at(d.pop("last_recycled_at", UNSET))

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
            person_required=person_required,
            created_at=created_at,
            category_id=category_id,
            recycle_count=recycle_count,
            last_recycled_at=last_recycled_at,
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
