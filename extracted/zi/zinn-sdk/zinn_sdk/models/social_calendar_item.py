from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_calendar_item_first_comment_status import SocialCalendarItemFirstCommentStatus
from ..models.social_calendar_item_source import SocialCalendarItemSource
from ..types import UNSET, Unset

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
        connection_id (None | Unset | UUID):
        link (str | Unset):
        when (datetime.datetime | None | Unset):
        remote_url (str | Unset):
        error (str | Unset): A machine code; the UI renders it in the reader's language.
        first_comment (str | Unset): The comment added under the post once it is live.
        first_comment_status (SocialCalendarItemFirstCommentStatus | Unset): The first comment's own outcome. A failed
            comment never un-publishes the post.
        first_comment_url (str | Unset):
        first_comment_error (str | Unset): A machine code; the UI renders it in the reader's language.
    """

    id: UUID
    post_id: UUID
    source: SocialCalendarItemSource
    channel: str
    text: str
    status: str
    editable: bool
    connection_id: None | Unset | UUID = UNSET
    link: str | Unset = UNSET
    when: datetime.datetime | None | Unset = UNSET
    remote_url: str | Unset = UNSET
    error: str | Unset = UNSET
    first_comment: str | Unset = UNSET
    first_comment_status: SocialCalendarItemFirstCommentStatus | Unset = UNSET
    first_comment_url: str | Unset = UNSET
    first_comment_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        post_id = str(self.post_id)

        source = self.source.value

        channel = self.channel

        text = self.text

        status = self.status

        editable = self.editable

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

        first_comment = self.first_comment

        first_comment_status: str | Unset = UNSET
        if not isinstance(self.first_comment_status, Unset):
            first_comment_status = self.first_comment_status.value

        first_comment_url = self.first_comment_url

        first_comment_error = self.first_comment_error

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
        if first_comment is not UNSET:
            field_dict["first_comment"] = first_comment
        if first_comment_status is not UNSET:
            field_dict["first_comment_status"] = first_comment_status
        if first_comment_url is not UNSET:
            field_dict["first_comment_url"] = first_comment_url
        if first_comment_error is not UNSET:
            field_dict["first_comment_error"] = first_comment_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        post_id = UUID(d.pop("post_id"))

        source = SocialCalendarItemSource(d.pop("source"))

        channel = d.pop("channel")

        text = d.pop("text")

        status = d.pop("status")

        editable = d.pop("editable")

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

        first_comment = d.pop("first_comment", UNSET)

        _first_comment_status = d.pop("first_comment_status", UNSET)
        first_comment_status: SocialCalendarItemFirstCommentStatus | Unset
        if isinstance(_first_comment_status, Unset):
            first_comment_status = UNSET
        else:
            first_comment_status = SocialCalendarItemFirstCommentStatus(_first_comment_status)

        first_comment_url = d.pop("first_comment_url", UNSET)

        first_comment_error = d.pop("first_comment_error", UNSET)

        social_calendar_item = cls(
            id=id,
            post_id=post_id,
            source=source,
            channel=channel,
            text=text,
            status=status,
            editable=editable,
            connection_id=connection_id,
            link=link,
            when=when,
            remote_url=remote_url,
            error=error,
            first_comment=first_comment,
            first_comment_status=first_comment_status,
            first_comment_url=first_comment_url,
            first_comment_error=first_comment_error,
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
