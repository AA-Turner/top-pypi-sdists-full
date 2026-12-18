from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_variant_create_delete_after_hours import SocialVariantCreateDeleteAfterHours
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialVariantCreate")


@_attrs_define
class SocialVariantCreate:
    """
    Attributes:
        connection_id (UUID):
        text (str | Unset): This channel's copy. Empty uses the post body.
        first_comment (str | Unset):
        poll_options (list[str] | Unset): A poll's choices: 2 to 4, each at most 25 characters, on a channel whose
            catalogue entry lists `syndication:poll`. The post text is the question (Telegram and Discord hold it to 300
            characters). Refused at compose with `poll_unsupported`, `poll_options` or `poll_hours`. A poll carries no
            image.
        poll_hours (int | Unset): How long the poll stays open, 1 to 168 hours (required with a poll).
        thread (list[str] | Unset): A thread's follow-on parts, in order, on a channel whose catalogue entry lists
            `syndication:thread` (Mastodon, Bluesky, X, Threads). Each part replies to the one before it once the post is
            live. Blank parts are dropped; at most 24 remain, each within the channel's limit. Refused at compose with
            `thread_unsupported`, `thread_parts` or `too_long`.
        as_story (bool | Unset): Post the first library image or video as a 24-hour Story instead of a feed post, on a
            channel whose catalogue entry lists `syndication:story` (Instagram, Facebook Pages). A Story shows no caption,
            link or extra images. Refused at compose with `story_unsupported` or `story_needs_media`. Default: False.
        delete_after_hours (SocialVariantCreateDeleteAfterHours | Unset): Delete the post from the channel this many
            hours after it goes out (row 31): 24 (1 day), 168 (1 week), 720 (30 days) or 2160 (90 days); 0 keeps it. Only on
            a channel whose catalogue entry lists `syndication:delete` (Mastodon, Bluesky, Telegram, Discord); Instagram's
            API cannot delete a post. Refused at compose with `delete_after_hours` or `delete_unsupported`. Default:
            SocialVariantCreateDeleteAfterHours.VALUE_0.
        scheduled_at (datetime.datetime | None | Unset):
        media_ids (list[UUID] | Unset):
    """

    connection_id: UUID
    text: str | Unset = UNSET
    first_comment: str | Unset = UNSET
    poll_options: list[str] | Unset = UNSET
    poll_hours: int | Unset = UNSET
    thread: list[str] | Unset = UNSET
    as_story: bool | Unset = False
    delete_after_hours: SocialVariantCreateDeleteAfterHours | Unset = SocialVariantCreateDeleteAfterHours.VALUE_0
    scheduled_at: datetime.datetime | None | Unset = UNSET
    media_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        text = self.text

        first_comment = self.first_comment

        poll_options: list[str] | Unset = UNSET
        if not isinstance(self.poll_options, Unset):
            poll_options = self.poll_options

        poll_hours = self.poll_hours

        thread: list[str] | Unset = UNSET
        if not isinstance(self.thread, Unset):
            thread = self.thread

        as_story = self.as_story

        delete_after_hours: int | Unset = UNSET
        if not isinstance(self.delete_after_hours, Unset):
            delete_after_hours = self.delete_after_hours.value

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
        if poll_options is not UNSET:
            field_dict["poll_options"] = poll_options
        if poll_hours is not UNSET:
            field_dict["poll_hours"] = poll_hours
        if thread is not UNSET:
            field_dict["thread"] = thread
        if as_story is not UNSET:
            field_dict["as_story"] = as_story
        if delete_after_hours is not UNSET:
            field_dict["delete_after_hours"] = delete_after_hours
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

        poll_options = cast(list[str], d.pop("poll_options", UNSET))

        poll_hours = d.pop("poll_hours", UNSET)

        thread = cast(list[str], d.pop("thread", UNSET))

        as_story = d.pop("as_story", UNSET)

        _delete_after_hours = d.pop("delete_after_hours", UNSET)
        delete_after_hours: SocialVariantCreateDeleteAfterHours | Unset
        if isinstance(_delete_after_hours, Unset):
            delete_after_hours = UNSET
        else:
            delete_after_hours = SocialVariantCreateDeleteAfterHours(_delete_after_hours)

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
            poll_options=poll_options,
            poll_hours=poll_hours,
            thread=thread,
            as_story=as_story,
            delete_after_hours=delete_after_hours,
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
