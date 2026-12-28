from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_calendar_item_delete_status import SocialCalendarItemDeleteStatus
from ..models.social_calendar_item_first_comment_status import SocialCalendarItemFirstCommentStatus
from ..models.social_calendar_item_source import SocialCalendarItemSource
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.social_calendar_item_cover_type_0 import SocialCalendarItemCoverType0
    from ..models.social_calendar_item_thread_posted_item import SocialCalendarItemThreadPostedItem
    from ..models.social_person_required import SocialPersonRequired


T = TypeVar("T", bound="SocialCalendarItem")


@_attrs_define
class SocialCalendarItem:
    """
    Attributes:
        id (UUID):
        post_id (UUID):
        source (SocialCalendarItemSource):
        channel (str):
        text (str):
        status (str): A SocialVariantStatus, or a syndication PostStatus for content_post.
        editable (bool):
        person_required (SocialPersonRequired | Unset): Present when a YouTube post was saved but waits. YouTube asks
            for a person's approval of every video, so a post made by an API key, an AI agent, a feed or a webhook goes out
            only after someone signed in to the account approves it at `url`.
        connection_id (None | Unset | UUID):
        link (str | Unset):
        when (datetime.datetime | None | Unset):
        remote_url (str | Unset):
        error (str | Unset): A machine code; the UI renders it in the reader's language.
        in_tiktok_inbox (bool | Unset): True while `status` is posted but the video is a draft in the creator's TikTok
            inbox: it is not public until the creator taps Post in TikTok.
        first_comment (str | Unset): The comment added under the post once it is live.
        first_comment_status (SocialCalendarItemFirstCommentStatus | Unset): The first comment's own outcome. A failed
            comment never un-publishes the post.
        first_comment_url (str | Unset):
        first_comment_error (str | Unset): A machine code; the UI renders it in the reader's language.
        poll_options (list[str] | Unset): The poll's choices; empty when the post carries no poll.
        poll_hours (int | Unset): How long the poll stays open, in hours; 0 with no poll.
        thread (list[str] | Unset): A thread's follow-on parts, in order (row 9); the post text is part one.
        thread_posted (list[SocialCalendarItemThreadPostedItem] | Unset): Every part that went out, in order. Part one
            is the variant itself.
        thread_error (str | Unset): Why the thread stopped short (a machine code); empty when every part went out.
        as_story (bool | Unset): Posted as a 24-hour Story (Instagram, Facebook Pages, row 9).
        delete_after_hours (int | Unset): Auto-delete delay in hours after the post went out (row 31); 0 keeps the post.
        delete_at (datetime.datetime | None | Unset): When the post is due to be deleted from the channel; null when it
            is kept or already handled.
        delete_status (SocialCalendarItemDeleteStatus | Unset): Auto-delete outcome. Empty while the post is kept or the
            delete is still due.
        delete_error (str | Unset): Why the delete failed (a machine code); the UI renders it in the reader's language.
        cover (None | SocialCalendarItemCoverType0 | Unset): The first image or video the channel shows, for the feed
            preview (row 10); null with no media.
    """

    id: UUID
    post_id: UUID
    source: SocialCalendarItemSource
    channel: str
    text: str
    status: str
    editable: bool
    person_required: SocialPersonRequired | Unset = UNSET
    connection_id: None | Unset | UUID = UNSET
    link: str | Unset = UNSET
    when: datetime.datetime | None | Unset = UNSET
    remote_url: str | Unset = UNSET
    error: str | Unset = UNSET
    in_tiktok_inbox: bool | Unset = UNSET
    first_comment: str | Unset = UNSET
    first_comment_status: SocialCalendarItemFirstCommentStatus | Unset = UNSET
    first_comment_url: str | Unset = UNSET
    first_comment_error: str | Unset = UNSET
    poll_options: list[str] | Unset = UNSET
    poll_hours: int | Unset = UNSET
    thread: list[str] | Unset = UNSET
    thread_posted: list[SocialCalendarItemThreadPostedItem] | Unset = UNSET
    thread_error: str | Unset = UNSET
    as_story: bool | Unset = UNSET
    delete_after_hours: int | Unset = UNSET
    delete_at: datetime.datetime | None | Unset = UNSET
    delete_status: SocialCalendarItemDeleteStatus | Unset = UNSET
    delete_error: str | Unset = UNSET
    cover: None | SocialCalendarItemCoverType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.social_calendar_item_cover_type_0 import SocialCalendarItemCoverType0  # noqa: PLC0415

        id = str(self.id)

        post_id = str(self.post_id)

        source = self.source.value

        channel = self.channel

        text = self.text

        status = self.status

        editable = self.editable

        person_required: dict[str, Any] | Unset = UNSET
        if not isinstance(self.person_required, Unset):
            person_required = self.person_required.to_dict()

        connection_id: None | str | Unset
        if isinstance(self.connection_id, Unset):
            connection_id = UNSET
        elif isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        link = self.link

        when: None | str | Unset
        if isinstance(self.when, Unset):
            when = UNSET
        elif isinstance(self.when, datetime.datetime):
            when = self.when.isoformat()
        else:
            when = self.when

        remote_url = self.remote_url

        error = self.error

        in_tiktok_inbox = self.in_tiktok_inbox

        first_comment = self.first_comment

        first_comment_status: str | Unset = UNSET
        if not isinstance(self.first_comment_status, Unset):
            first_comment_status = self.first_comment_status.value

        first_comment_url = self.first_comment_url

        first_comment_error = self.first_comment_error

        poll_options: list[str] | Unset = UNSET
        if not isinstance(self.poll_options, Unset):
            poll_options = self.poll_options

        poll_hours = self.poll_hours

        thread: list[str] | Unset = UNSET
        if not isinstance(self.thread, Unset):
            thread = self.thread

        thread_posted: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.thread_posted, Unset):
            thread_posted = []
            for thread_posted_item_data in self.thread_posted:
                thread_posted_item = thread_posted_item_data.to_dict()
                thread_posted.append(thread_posted_item)

        thread_error = self.thread_error

        as_story = self.as_story

        delete_after_hours = self.delete_after_hours

        delete_at: None | str | Unset
        if isinstance(self.delete_at, Unset):
            delete_at = UNSET
        elif isinstance(self.delete_at, datetime.datetime):
            delete_at = self.delete_at.isoformat()
        else:
            delete_at = self.delete_at

        delete_status: str | Unset = UNSET
        if not isinstance(self.delete_status, Unset):
            delete_status = self.delete_status.value

        delete_error = self.delete_error

        cover: dict[str, Any] | None | Unset
        if isinstance(self.cover, Unset):
            cover = UNSET
        elif isinstance(self.cover, SocialCalendarItemCoverType0):
            cover = self.cover.to_dict()
        else:
            cover = self.cover

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "post_id": post_id,
                "source": source,
                "channel": channel,
                "text": text,
                "status": status,
                "editable": editable,
            }
        )
        if person_required is not UNSET:
            field_dict["person_required"] = person_required
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id
        if link is not UNSET:
            field_dict["link"] = link
        if when is not UNSET:
            field_dict["when"] = when
        if remote_url is not UNSET:
            field_dict["remote_url"] = remote_url
        if error is not UNSET:
            field_dict["error"] = error
        if in_tiktok_inbox is not UNSET:
            field_dict["in_tiktok_inbox"] = in_tiktok_inbox
        if first_comment is not UNSET:
            field_dict["first_comment"] = first_comment
        if first_comment_status is not UNSET:
            field_dict["first_comment_status"] = first_comment_status
        if first_comment_url is not UNSET:
            field_dict["first_comment_url"] = first_comment_url
        if first_comment_error is not UNSET:
            field_dict["first_comment_error"] = first_comment_error
        if poll_options is not UNSET:
            field_dict["poll_options"] = poll_options
        if poll_hours is not UNSET:
            field_dict["poll_hours"] = poll_hours
        if thread is not UNSET:
            field_dict["thread"] = thread
        if thread_posted is not UNSET:
            field_dict["thread_posted"] = thread_posted
        if thread_error is not UNSET:
            field_dict["thread_error"] = thread_error
        if as_story is not UNSET:
            field_dict["as_story"] = as_story
        if delete_after_hours is not UNSET:
            field_dict["delete_after_hours"] = delete_after_hours
        if delete_at is not UNSET:
            field_dict["delete_at"] = delete_at
        if delete_status is not UNSET:
            field_dict["delete_status"] = delete_status
        if delete_error is not UNSET:
            field_dict["delete_error"] = delete_error
        if cover is not UNSET:
            field_dict["cover"] = cover

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_calendar_item_cover_type_0 import SocialCalendarItemCoverType0  # noqa: PLC0415
        from ..models.social_calendar_item_thread_posted_item import SocialCalendarItemThreadPostedItem  # noqa: PLC0415
        from ..models.social_person_required import SocialPersonRequired  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        post_id = UUID(d.pop("post_id"))

        source = SocialCalendarItemSource(d.pop("source"))

        channel = d.pop("channel")

        text = d.pop("text")

        status = d.pop("status")

        editable = d.pop("editable")

        _person_required = d.pop("person_required", UNSET)
        person_required: SocialPersonRequired | Unset
        if isinstance(_person_required, Unset):
            person_required = UNSET
        else:
            person_required = SocialPersonRequired.from_dict(_person_required)

        def _parse_connection_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id", UNSET))

        link = d.pop("link", UNSET)

        def _parse_when(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                when_type_0 = datetime.datetime.fromisoformat(data)

                return when_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        when = _parse_when(d.pop("when", UNSET))

        remote_url = d.pop("remote_url", UNSET)

        error = d.pop("error", UNSET)

        in_tiktok_inbox = d.pop("in_tiktok_inbox", UNSET)

        first_comment = d.pop("first_comment", UNSET)

        _first_comment_status = d.pop("first_comment_status", UNSET)
        first_comment_status: SocialCalendarItemFirstCommentStatus | Unset
        if isinstance(_first_comment_status, Unset):
            first_comment_status = UNSET
        else:
            first_comment_status = SocialCalendarItemFirstCommentStatus(_first_comment_status)

        first_comment_url = d.pop("first_comment_url", UNSET)

        first_comment_error = d.pop("first_comment_error", UNSET)

        poll_options = cast(list[str], d.pop("poll_options", UNSET))

        poll_hours = d.pop("poll_hours", UNSET)

        thread = cast(list[str], d.pop("thread", UNSET))

        _thread_posted = d.pop("thread_posted", UNSET)
        thread_posted: list[SocialCalendarItemThreadPostedItem] | Unset = UNSET
        if _thread_posted is not UNSET:
            thread_posted = []
            for thread_posted_item_data in _thread_posted:
                thread_posted_item = SocialCalendarItemThreadPostedItem.from_dict(thread_posted_item_data)

                thread_posted.append(thread_posted_item)

        thread_error = d.pop("thread_error", UNSET)

        as_story = d.pop("as_story", UNSET)

        delete_after_hours = d.pop("delete_after_hours", UNSET)

        def _parse_delete_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                delete_at_type_0 = datetime.datetime.fromisoformat(data)

                return delete_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        delete_at = _parse_delete_at(d.pop("delete_at", UNSET))

        _delete_status = d.pop("delete_status", UNSET)
        delete_status: SocialCalendarItemDeleteStatus | Unset
        if isinstance(_delete_status, Unset):
            delete_status = UNSET
        else:
            delete_status = SocialCalendarItemDeleteStatus(_delete_status)

        delete_error = d.pop("delete_error", UNSET)

        def _parse_cover(data: object) -> None | SocialCalendarItemCoverType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                cover_type_0 = SocialCalendarItemCoverType0.from_dict(data)

                return cover_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SocialCalendarItemCoverType0 | Unset, data)

        cover = _parse_cover(d.pop("cover", UNSET))

        social_calendar_item = cls(
            id=id,
            post_id=post_id,
            source=source,
            channel=channel,
            text=text,
            status=status,
            editable=editable,
            person_required=person_required,
            connection_id=connection_id,
            link=link,
            when=when,
            remote_url=remote_url,
            error=error,
            in_tiktok_inbox=in_tiktok_inbox,
            first_comment=first_comment,
            first_comment_status=first_comment_status,
            first_comment_url=first_comment_url,
            first_comment_error=first_comment_error,
            poll_options=poll_options,
            poll_hours=poll_hours,
            thread=thread,
            thread_posted=thread_posted,
            thread_error=thread_error,
            as_story=as_story,
            delete_after_hours=delete_after_hours,
            delete_at=delete_at,
            delete_status=delete_status,
            delete_error=delete_error,
            cover=cover,
        )

        social_calendar_item.additional_properties = d
        return social_calendar_item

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
