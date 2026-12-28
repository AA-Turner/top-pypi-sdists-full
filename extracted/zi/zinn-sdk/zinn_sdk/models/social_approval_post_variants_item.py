from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_approval_post_variants_item_visibility import SocialApprovalPostVariantsItemVisibility
from ..models.social_approval_post_variants_item_visibility_reason import SocialApprovalPostVariantsItemVisibilityReason
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_approval_post_variants_item_media_item import SocialApprovalPostVariantsItemMediaItem


T = TypeVar("T", bound="SocialApprovalPostVariantsItem")


@_attrs_define
class SocialApprovalPostVariantsItem:
    """
    Attributes:
        needs_person (bool): This network needs a signed-in person's approval.
        media (list[SocialApprovalPostVariantsItemMediaItem]): The images and videos that go out on this network.
        id (UUID):
        channel (str):
        text (str):
        status (str):
        visibility (SocialApprovalPostVariantsItemVisibility | Unset): Who will be able to see the YouTube video. Empty
            for other networks.
        visibility_reason (SocialApprovalPostVariantsItemVisibilityReason | Unset): app_in_review = Google is still
            reviewing our app, so every video is uploaded as private whatever the connection asks for.
        scheduled_at (datetime.datetime | None | Unset):
    """

    needs_person: bool
    media: list[SocialApprovalPostVariantsItemMediaItem]
    id: UUID
    channel: str
    text: str
    status: str
    visibility: SocialApprovalPostVariantsItemVisibility | Unset = UNSET
    visibility_reason: SocialApprovalPostVariantsItemVisibilityReason | Unset = UNSET
    scheduled_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        needs_person = self.needs_person

        media = []
        for media_item_data in self.media:
            media_item = media_item_data.to_dict()
            media.append(media_item)

        id = str(self.id)

        channel = self.channel

        text = self.text

        status = self.status

        visibility: str | Unset = UNSET
        if not isinstance(self.visibility, Unset):
            visibility = self.visibility.value

        visibility_reason: str | Unset = UNSET
        if not isinstance(self.visibility_reason, Unset):
            visibility_reason = self.visibility_reason.value

        scheduled_at: None | str | Unset
        if isinstance(self.scheduled_at, Unset):
            scheduled_at = UNSET
        elif isinstance(self.scheduled_at, datetime.datetime):
            scheduled_at = self.scheduled_at.isoformat()
        else:
            scheduled_at = self.scheduled_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "needs_person": needs_person,
                "media": media,
                "id": id,
                "channel": channel,
                "text": text,
                "status": status,
            }
        )
        if visibility is not UNSET:
            field_dict["visibility"] = visibility
        if visibility_reason is not UNSET:
            field_dict["visibility_reason"] = visibility_reason
        if scheduled_at is not UNSET:
            field_dict["scheduled_at"] = scheduled_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_approval_post_variants_item_media_item import SocialApprovalPostVariantsItemMediaItem  # noqa: PLC0415

        d = dict(src_dict)
        needs_person = d.pop("needs_person")

        media = []
        _media = d.pop("media")
        for media_item_data in _media:
            media_item = SocialApprovalPostVariantsItemMediaItem.from_dict(media_item_data)

            media.append(media_item)

        id = UUID(d.pop("id"))

        channel = d.pop("channel")

        text = d.pop("text")

        status = d.pop("status")

        _visibility = d.pop("visibility", UNSET)
        visibility: SocialApprovalPostVariantsItemVisibility | Unset
        if isinstance(_visibility, Unset):
            visibility = UNSET
        else:
            visibility = SocialApprovalPostVariantsItemVisibility(_visibility)

        _visibility_reason = d.pop("visibility_reason", UNSET)
        visibility_reason: SocialApprovalPostVariantsItemVisibilityReason | Unset
        if isinstance(_visibility_reason, Unset):
            visibility_reason = UNSET
        else:
            visibility_reason = SocialApprovalPostVariantsItemVisibilityReason(_visibility_reason)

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

        social_approval_post_variants_item = cls(
            needs_person=needs_person,
            media=media,
            id=id,
            channel=channel,
            text=text,
            status=status,
            visibility=visibility,
            visibility_reason=visibility_reason,
            scheduled_at=scheduled_at,
        )

        social_approval_post_variants_item.additional_properties = d
        return social_approval_post_variants_item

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
