from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_webhook_event_post_post_status import SocialWebhookEventPostPostStatus

T = TypeVar("T", bound="SocialWebhookEventPostPost")


@_attrs_define
class SocialWebhookEventPostPost:
    """
    Attributes:
        id (UUID):
        variant_id (UUID):
        connection_id (None | UUID):
        channel (str):
        status (SocialWebhookEventPostPostStatus):
        text (str):
        scheduled_at (datetime.datetime | None):
        posted_at (datetime.datetime | None):
        url (None | str): The published post's address.
        error (None | str): A failure code, never a sentence.
    """

    id: UUID
    variant_id: UUID
    connection_id: None | UUID
    channel: str
    status: SocialWebhookEventPostPostStatus
    text: str
    scheduled_at: datetime.datetime | None
    posted_at: datetime.datetime | None
    url: None | str
    error: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        variant_id = str(self.variant_id)

        connection_id: None | str
        if isinstance(self.connection_id, UUID):
            connection_id = str(self.connection_id)
        else:
            connection_id = self.connection_id

        channel = self.channel

        status = self.status.value

        text = self.text

        scheduled_at: None | str
        if isinstance(self.scheduled_at, datetime.datetime):
            scheduled_at = self.scheduled_at.isoformat()
        else:
            scheduled_at = self.scheduled_at

        posted_at: None | str
        if isinstance(self.posted_at, datetime.datetime):
            posted_at = self.posted_at.isoformat()
        else:
            posted_at = self.posted_at

        url: None | str
        url = self.url

        error: None | str
        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "variant_id": variant_id,
                "connection_id": connection_id,
                "channel": channel,
                "status": status,
                "text": text,
                "scheduled_at": scheduled_at,
                "posted_at": posted_at,
                "url": url,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        variant_id = UUID(d.pop("variant_id"))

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

        channel = d.pop("channel")

        status = SocialWebhookEventPostPostStatus(d.pop("status"))

        text = d.pop("text")

        def _parse_scheduled_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scheduled_at_type_0 = datetime.datetime.fromisoformat(data)

                return scheduled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        scheduled_at = _parse_scheduled_at(d.pop("scheduled_at"))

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

        def _parse_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        url = _parse_url(d.pop("url"))

        def _parse_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        error = _parse_error(d.pop("error"))

        social_webhook_event_post_post = cls(
            id=id,
            variant_id=variant_id,
            connection_id=connection_id,
            channel=channel,
            status=status,
            text=text,
            scheduled_at=scheduled_at,
            posted_at=posted_at,
            url=url,
            error=error,
        )

        social_webhook_event_post_post.additional_properties = d
        return social_webhook_event_post_post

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
