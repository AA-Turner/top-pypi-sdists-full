from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialListeningHit")


@_attrs_define
class SocialListeningHit:
    """
    Attributes:
        id (UUID):
        query_id (UUID):
        channel (str):
        author_handle (str):
        author_name (str):
        text (str):
        url (str):
        sentiment (None | str):
        found_at (datetime.datetime):
    """

    id: UUID
    query_id: UUID
    channel: str
    author_handle: str
    author_name: str
    text: str
    url: str
    sentiment: None | str
    found_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        query_id = str(self.query_id)

        channel = self.channel

        author_handle = self.author_handle

        author_name = self.author_name

        text = self.text

        url = self.url

        sentiment: None | str
        sentiment = self.sentiment

        found_at = self.found_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "queryId": query_id,
                "channel": channel,
                "authorHandle": author_handle,
                "authorName": author_name,
                "text": text,
                "url": url,
                "sentiment": sentiment,
                "foundAt": found_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        query_id = UUID(d.pop("queryId"))

        channel = d.pop("channel")

        author_handle = d.pop("authorHandle")

        author_name = d.pop("authorName")

        text = d.pop("text")

        url = d.pop("url")

        def _parse_sentiment(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        sentiment = _parse_sentiment(d.pop("sentiment"))

        found_at = datetime.datetime.fromisoformat(d.pop("foundAt"))

        social_listening_hit = cls(
            id=id,
            query_id=query_id,
            channel=channel,
            author_handle=author_handle,
            author_name=author_name,
            text=text,
            url=url,
            sentiment=sentiment,
            found_at=found_at,
        )

        social_listening_hit.additional_properties = d
        return social_listening_hit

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
