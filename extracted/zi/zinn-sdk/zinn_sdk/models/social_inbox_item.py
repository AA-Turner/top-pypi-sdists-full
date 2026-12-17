from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_inbox_item_kind import SocialInboxItemKind
from ..models.social_inbox_item_sentiment import SocialInboxItemSentiment
from ..models.social_inbox_item_status import SocialInboxItemStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialInboxItem")


@_attrs_define
class SocialInboxItem:
    """
    Attributes:
        id (UUID):
        connection_id (UUID):
        channel (str):
        kind (SocialInboxItemKind):
        author_handle (str):
        author_name (str):
        text (str):
        url (str):
        received_at (datetime.datetime):
        status (SocialInboxItemStatus):
        assignee_id (None | UUID):
        assignee_name (None | str):
        replied_at (datetime.datetime | None):
        reply_url (None | str):
        sentiment (SocialInboxItemSentiment): Read by the AI reply suggester; null until asked.
        auto_rule_id (None | Unset | UUID): The auto-reply rule that answered this message (row 26); null when a person
            did or nobody has.
        rating (int | None | Unset): A review's stars (row 25); null for a message, or a review without stars (a
            Facebook recommendation).
    """

    id: UUID
    connection_id: UUID
    channel: str
    kind: SocialInboxItemKind
    author_handle: str
    author_name: str
    text: str
    url: str
    received_at: datetime.datetime
    status: SocialInboxItemStatus
    assignee_id: None | UUID
    assignee_name: None | str
    replied_at: datetime.datetime | None
    reply_url: None | str
    sentiment: SocialInboxItemSentiment
    auto_rule_id: None | Unset | UUID = UNSET
    rating: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        connection_id = str(self.connection_id)

        channel = self.channel

        kind = self.kind.value

        author_handle = self.author_handle

        author_name = self.author_name

        text = self.text

        url = self.url

        received_at = self.received_at.isoformat()

        status = self.status.value

        assignee_id: None | str
        if isinstance(self.assignee_id, UUID):
            assignee_id = str(self.assignee_id)
        else:
            assignee_id = self.assignee_id

        assignee_name: None | str
        assignee_name = self.assignee_name

        replied_at: None | str
        if isinstance(self.replied_at, datetime.datetime):
            replied_at = self.replied_at.isoformat()
        else:
            replied_at = self.replied_at

        reply_url: None | str
        reply_url = self.reply_url

        sentiment = self.sentiment.value

        auto_rule_id: None | str | Unset
        if isinstance(self.auto_rule_id, Unset):
            auto_rule_id = UNSET
        elif isinstance(self.auto_rule_id, UUID):
            auto_rule_id = str(self.auto_rule_id)
        else:
            auto_rule_id = self.auto_rule_id

        rating: int | None | Unset
        if isinstance(self.rating, Unset):
            rating = UNSET
        else:
            rating = self.rating

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "connection_id": connection_id,
                "channel": channel,
                "kind": kind,
                "author_handle": author_handle,
                "author_name": author_name,
                "text": text,
                "url": url,
                "received_at": received_at,
                "status": status,
                "assignee_id": assignee_id,
                "assignee_name": assignee_name,
                "replied_at": replied_at,
                "reply_url": reply_url,
                "sentiment": sentiment,
            }
        )
        if auto_rule_id is not UNSET:
            field_dict["auto_rule_id"] = auto_rule_id
        if rating is not UNSET:
            field_dict["rating"] = rating

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        connection_id = UUID(d.pop("connection_id"))

        channel = d.pop("channel")

        kind = SocialInboxItemKind(d.pop("kind"))

        author_handle = d.pop("author_handle")

        author_name = d.pop("author_name")

        text = d.pop("text")

        url = d.pop("url")

        received_at = datetime.datetime.fromisoformat(d.pop("received_at"))

        status = SocialInboxItemStatus(d.pop("status"))

        def _parse_assignee_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                assignee_id_type_0 = UUID(data)

                return assignee_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        assignee_id = _parse_assignee_id(d.pop("assignee_id"))

        def _parse_assignee_name(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        assignee_name = _parse_assignee_name(d.pop("assignee_name"))

        def _parse_replied_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replied_at_type_0 = datetime.datetime.fromisoformat(data)

                return replied_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        replied_at = _parse_replied_at(d.pop("replied_at"))

        def _parse_reply_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        reply_url = _parse_reply_url(d.pop("reply_url"))

        sentiment = SocialInboxItemSentiment(d.pop("sentiment"))

        def _parse_auto_rule_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_rule_id_type_0 = UUID(data)

                return auto_rule_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        auto_rule_id = _parse_auto_rule_id(d.pop("auto_rule_id", UNSET))

        def _parse_rating(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        rating = _parse_rating(d.pop("rating", UNSET))

        social_inbox_item = cls(
            id=id,
            connection_id=connection_id,
            channel=channel,
            kind=kind,
            author_handle=author_handle,
            author_name=author_name,
            text=text,
            url=url,
            received_at=received_at,
            status=status,
            assignee_id=assignee_id,
            assignee_name=assignee_name,
            replied_at=replied_at,
            reply_url=reply_url,
            sentiment=sentiment,
            auto_rule_id=auto_rule_id,
            rating=rating,
        )

        social_inbox_item.additional_properties = d
        return social_inbox_item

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
