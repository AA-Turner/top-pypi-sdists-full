from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialShortLink")


@_attrs_define
class SocialShortLink:
    """
    Attributes:
        id (UUID):
        code (str):
        short_url (str):
        original_url (str):
        target_url (str): The original URL with the UTM tags added.
        channel (str): The network the post went to (empty when unknown).
        clicks (int):
        last_clicked_at (datetime.datetime | None):
        created_at (datetime.datetime):
        post_id (None | UUID):
        post_text (str): The first 140 characters of the post.
        remote_url (str): The post on the network, when known.
    """

    id: UUID
    code: str
    short_url: str
    original_url: str
    target_url: str
    channel: str
    clicks: int
    last_clicked_at: datetime.datetime | None
    created_at: datetime.datetime
    post_id: None | UUID
    post_text: str
    remote_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        code = self.code

        short_url = self.short_url

        original_url = self.original_url

        target_url = self.target_url

        channel = self.channel

        clicks = self.clicks

        last_clicked_at: None | str
        if isinstance(self.last_clicked_at, datetime.datetime):
            last_clicked_at = self.last_clicked_at.isoformat()
        else:
            last_clicked_at = self.last_clicked_at

        created_at = self.created_at.isoformat()

        post_id: None | str
        if isinstance(self.post_id, UUID):
            post_id = str(self.post_id)
        else:
            post_id = self.post_id

        post_text = self.post_text

        remote_url = self.remote_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "code": code,
                "short_url": short_url,
                "original_url": original_url,
                "target_url": target_url,
                "channel": channel,
                "clicks": clicks,
                "last_clicked_at": last_clicked_at,
                "created_at": created_at,
                "post_id": post_id,
                "post_text": post_text,
                "remote_url": remote_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        code = d.pop("code")

        short_url = d.pop("short_url")

        original_url = d.pop("original_url")

        target_url = d.pop("target_url")

        channel = d.pop("channel")

        clicks = d.pop("clicks")

        def _parse_last_clicked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_clicked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_clicked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_clicked_at = _parse_last_clicked_at(d.pop("last_clicked_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_post_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                post_id_type_0 = UUID(data)

                return post_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        post_id = _parse_post_id(d.pop("post_id"))

        post_text = d.pop("post_text")

        remote_url = d.pop("remote_url")

        social_short_link = cls(
            id=id,
            code=code,
            short_url=short_url,
            original_url=original_url,
            target_url=target_url,
            channel=channel,
            clicks=clicks,
            last_clicked_at=last_clicked_at,
            created_at=created_at,
            post_id=post_id,
            post_text=post_text,
            remote_url=remote_url,
        )

        social_short_link.additional_properties = d
        return social_short_link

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
