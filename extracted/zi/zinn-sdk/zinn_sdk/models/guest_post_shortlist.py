from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="GuestPostShortlist")


@_attrs_define
class GuestPostShortlist:
    """
    Attributes:
        id (str):
        name (str):
        site_count (int):
        shared (bool):
        share_token (None | str):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: str
    name: str
    site_count: int
    shared: bool
    share_token: None | str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        site_count = self.site_count

        shared = self.shared

        share_token: None | str
        share_token = self.share_token

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "site_count": site_count,
                "shared": shared,
                "share_token": share_token,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        site_count = d.pop("site_count")

        shared = d.pop("shared")

        def _parse_share_token(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        share_token = _parse_share_token(d.pop("share_token"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        guest_post_shortlist = cls(
            id=id,
            name=name,
            site_count=site_count,
            shared=shared,
            share_token=share_token,
            created_at=created_at,
            updated_at=updated_at,
        )

        guest_post_shortlist.additional_properties = d
        return guest_post_shortlist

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
