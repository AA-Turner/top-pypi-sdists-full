from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialAdvocacyPost")


@_attrs_define
class SocialAdvocacyPost:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        text (str):
        link (None | str):
        note (None | str): A tip for staff; shown, never shared.
        paused (bool):
        shares (int | None):
        networks (list[str]): Where this post can be shared (Facebook and Reddit need a link).
        shared_to (list[str]): Networks the caller already shared it to.
        created_at (datetime.datetime | None):
    """

    id: UUID
    org_id: UUID
    text: str
    link: None | str
    note: None | str
    paused: bool
    shares: int | None
    networks: list[str]
    shared_to: list[str]
    created_at: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        text = self.text

        link: None | str
        link = self.link

        note: None | str
        note = self.note

        paused = self.paused

        shares: int | None
        shares = self.shares

        networks = self.networks

        shared_to = self.shared_to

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
                "orgId": org_id,
                "text": text,
                "link": link,
                "note": note,
                "paused": paused,
                "shares": shares,
                "networks": networks,
                "sharedTo": shared_to,
                "createdAt": created_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("orgId"))

        text = d.pop("text")

        def _parse_link(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        link = _parse_link(d.pop("link"))

        def _parse_note(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        note = _parse_note(d.pop("note"))

        paused = d.pop("paused")

        def _parse_shares(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        shares = _parse_shares(d.pop("shares"))

        networks = cast(list[str], d.pop("networks"))

        shared_to = cast(list[str], d.pop("sharedTo"))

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

        created_at = _parse_created_at(d.pop("createdAt"))

        social_advocacy_post = cls(
            id=id,
            org_id=org_id,
            text=text,
            link=link,
            note=note,
            paused=paused,
            shares=shares,
            networks=networks,
            shared_to=shared_to,
            created_at=created_at,
        )

        social_advocacy_post.additional_properties = d
        return social_advocacy_post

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
