from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_feed_mode import SocialFeedMode

T = TypeVar("T", bound="SocialFeed")


@_attrs_define
class SocialFeed:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        url (str):
        name (str):
        connection_ids (list[UUID]):
        mode (SocialFeedMode):
        enabled (bool):
        seeded (bool): True once the first good read recorded the existing items (nothing is posted for them).
        last_attempted_at (datetime.datetime | None):
        last_ok_at (datetime.datetime | None):
        last_error (str): Empty when the last read was good; otherwise a code (bad_url, not_a_feed, unreachable,
            too_many_redirects, no_channels).
        posts_created (int):
        created_at (datetime.datetime | None):
    """

    id: UUID
    org_id: UUID
    url: str
    name: str
    connection_ids: list[UUID]
    mode: SocialFeedMode
    enabled: bool
    seeded: bool
    last_attempted_at: datetime.datetime | None
    last_ok_at: datetime.datetime | None
    last_error: str
    posts_created: int
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        url = self.url

        name = self.name

        connection_ids = []
        for connection_ids_item_data in self.connection_ids:
            connection_ids_item = str(connection_ids_item_data)
            connection_ids.append(connection_ids_item)

        mode = self.mode.value

        enabled = self.enabled

        seeded = self.seeded

        last_attempted_at: None | str
        if isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_ok_at: None | str
        if isinstance(self.last_ok_at, datetime.datetime):
            last_ok_at = self.last_ok_at.isoformat()
        else:
            last_ok_at = self.last_ok_at

        last_error = self.last_error

        posts_created = self.posts_created

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "url": url,
                "name": name,
                "connection_ids": connection_ids,
                "mode": mode,
                "enabled": enabled,
                "seeded": seeded,
                "last_attempted_at": last_attempted_at,
                "last_ok_at": last_ok_at,
                "last_error": last_error,
                "posts_created": posts_created,
                "created_at": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        url = d.pop("url")

        name = d.pop("name")

        connection_ids = []
        _connection_ids = d.pop("connection_ids")
        for connection_ids_item_data in _connection_ids:
            connection_ids_item = UUID(connection_ids_item_data)

            connection_ids.append(connection_ids_item)

        mode = SocialFeedMode(d.pop("mode"))

        enabled = d.pop("enabled")

        seeded = d.pop("seeded")

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at"))

        def _parse_last_ok_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_ok_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_ok_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_ok_at = _parse_last_ok_at(d.pop("last_ok_at"))

        last_error = d.pop("last_error")

        posts_created = d.pop("posts_created")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        social_feed = cls(
            id=id,
            org_id=org_id,
            url=url,
            name=name,
            connection_ids=connection_ids,
            mode=mode,
            enabled=enabled,
            seeded=seeded,
            last_attempted_at=last_attempted_at,
            last_ok_at=last_ok_at,
            last_error=last_error,
            posts_created=posts_created,
            created_at=created_at,
        )

        social_feed.additional_properties = d
        return social_feed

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
