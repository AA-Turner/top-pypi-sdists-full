from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SocialCategory")


@_attrs_define
class SocialCategory:
    """
    Attributes:
        id (UUID):
        org_id (UUID):
        name (str):
        evergreen (bool): Its posts go back into their channels' queues on the rule below.
        min_gap_days (int): A post goes again only when its last post on that channel is at least this many days old.
            Never under 15: a repeat inside 14 days is refused as a look-alike post.
        ends_on (datetime.date | None): The last day posts are recycled (inclusive); null means no end.
        post_count (int):
        updated_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    name: str
    evergreen: bool
    min_gap_days: int
    ends_on: datetime.date | None
    post_count: int
    updated_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        name = self.name

        evergreen = self.evergreen

        min_gap_days = self.min_gap_days

        ends_on: None | str
        if isinstance(self.ends_on, datetime.date):
            ends_on = self.ends_on.isoformat()
        else:
            ends_on = self.ends_on

        post_count = self.post_count

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "name": name,
                "evergreen": evergreen,
                "min_gap_days": min_gap_days,
                "ends_on": ends_on,
                "post_count": post_count,
            }
        )
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        evergreen = d.pop("evergreen")

        min_gap_days = d.pop("min_gap_days")

        def _parse_ends_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_on_type_0 = datetime.date.fromisoformat(data)

                return ends_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        ends_on = _parse_ends_on(d.pop("ends_on"))

        post_count = d.pop("post_count")

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

        social_category = cls(
            id=id,
            org_id=org_id,
            name=name,
            evergreen=evergreen,
            min_gap_days=min_gap_days,
            ends_on=ends_on,
            post_count=post_count,
            updated_at=updated_at,
        )

        social_category.additional_properties = d
        return social_category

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
