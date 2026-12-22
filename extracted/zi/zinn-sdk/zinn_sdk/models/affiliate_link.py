from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AffiliateLink")


@_attrs_define
class AffiliateLink:
    """
    Attributes:
        id (UUID):
        slug (str): The sub-id, sent as `utm_campaign`.
        destination_path (str):
        name (str):
        url (str): The full link to share.
        created_at (datetime.datetime | None):
        archived_at (datetime.datetime | None):
        clicks (int):
        first_touches (int):
        signups (int):
    """

    id: UUID
    slug: str
    destination_path: str
    name: str
    url: str
    created_at: datetime.datetime | None
    archived_at: datetime.datetime | None
    clicks: int
    first_touches: int
    signups: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        slug = self.slug

        destination_path = self.destination_path

        name = self.name

        url = self.url

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        archived_at: None | str
        if isinstance(self.archived_at, datetime.datetime):
            archived_at = self.archived_at.isoformat()
        else:
            archived_at = self.archived_at

        clicks = self.clicks

        first_touches = self.first_touches

        signups = self.signups

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "slug": slug,
                "destination_path": destination_path,
                "name": name,
                "url": url,
                "created_at": created_at,
                "archived_at": archived_at,
                "clicks": clicks,
                "first_touches": first_touches,
                "signups": signups,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        slug = d.pop("slug")

        destination_path = d.pop("destination_path")

        name = d.pop("name")

        url = d.pop("url")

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

        def _parse_archived_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                archived_at_type_0 = datetime.datetime.fromisoformat(data)

                return archived_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        archived_at = _parse_archived_at(d.pop("archived_at"))

        clicks = d.pop("clicks")

        first_touches = d.pop("first_touches")

        signups = d.pop("signups")

        affiliate_link = cls(
            id=id,
            slug=slug,
            destination_path=destination_path,
            name=name,
            url=url,
            created_at=created_at,
            archived_at=archived_at,
            clicks=clicks,
            first_touches=first_touches,
            signups=signups,
        )

        affiliate_link.additional_properties = d
        return affiliate_link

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
