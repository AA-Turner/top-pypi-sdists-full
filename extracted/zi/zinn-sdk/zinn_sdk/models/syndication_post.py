from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.syndication_post_status import SyndicationPostStatus

T = TypeVar("T", bound="SyndicationPost")


@_attrs_define
class SyndicationPost:
    """One post to one channel, settled independently of every sibling.

    Attributes:
        id (UUID):
        channel (str):
        connection_id (None | UUID):
        connection_label (str):
        status (SyndicationPostStatus): ⛔⛔ `needs_reconnect` is NOT `failed`. `skipped` means the customer said no or
            the connection was removed — nothing went wrong.
        text (str):
        remote_url (str): The live post, read back from the channel where it returns one. ⛔ Empty where the vendor gives
            us nothing to build a URL from (a Slack incoming webhook answers the literal string `ok`) — empty is honest, a
            composed link would 404.
        dropped (list[list[str]]): `[[field, reason], …]` — what this channel could not carry, and WHY. The reason
            travels: "no image endpoint" and "the upload was refused" are different problems with different next steps.
        error (str): A machine code, never a sentence.
        cost_micros (int): What this post cost us, in USD micros. One line per channel per post.
        character_limit (int | None):
        posted_at (datetime.datetime | None):
    """

    id: UUID
    channel: str
    connection_id: None | UUID
    connection_label: str
    status: SyndicationPostStatus
    text: str
    remote_url: str
    dropped: list[list[str]]
    error: str
    cost_micros: int
    character_limit: int | None
    posted_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        channel = self.channel

        connection_id: None | str
        if isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        connection_label = self.connection_label

        status = self.status.value

        text = self.text

        remote_url = self.remote_url

        dropped = []
        for dropped_item_data in self.dropped:
            dropped_item = dropped_item_data

            dropped.append(dropped_item)

        error = self.error

        cost_micros = self.cost_micros

        character_limit: int | None
        character_limit = self.character_limit

        posted_at: None | str
        if isinstance(self.posted_at, datetime.datetime):
            posted_at = self.posted_at.isoformat()
        else:
            posted_at = self.posted_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "channel": channel,
                "connection_id": connection_id,
                "connection_label": connection_label,
                "status": status,
                "text": text,
                "remote_url": remote_url,
                "dropped": dropped,
                "error": error,
                "cost_micros": cost_micros,
                "character_limit": character_limit,
                "posted_at": posted_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        channel = d.pop("channel")

        def _parse_connection_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connection_id_type_0 = UUID(data)

                return connection_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        connection_id = _parse_connection_id(d.pop("connection_id"))

        connection_label = d.pop("connection_label")

        status = SyndicationPostStatus(d.pop("status"))

        text = d.pop("text")

        remote_url = d.pop("remote_url")

        dropped = []
        _dropped = d.pop("dropped")
        for dropped_item_data in _dropped:
            dropped_item = cast(list[str], dropped_item_data)

            dropped.append(dropped_item)

        error = d.pop("error")

        cost_micros = d.pop("cost_micros")

        def _parse_character_limit(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        character_limit = _parse_character_limit(d.pop("character_limit"))

        def _parse_posted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                posted_at_type_0 = datetime.datetime.fromisoformat(data)

                return posted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        posted_at = _parse_posted_at(d.pop("posted_at"))

        syndication_post = cls(
            id=id,
            channel=channel,
            connection_id=connection_id,
            connection_label=connection_label,
            status=status,
            text=text,
            remote_url=remote_url,
            dropped=dropped,
            error=error,
            cost_micros=cost_micros,
            character_limit=character_limit,
            posted_at=posted_at,
        )

        syndication_post.additional_properties = d
        return syndication_post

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
