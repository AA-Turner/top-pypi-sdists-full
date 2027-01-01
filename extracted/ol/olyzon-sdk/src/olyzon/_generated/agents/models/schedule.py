from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Schedule")


@_attrs_define
class Schedule:
    """A schedule of a conversation.

    Attributes:
        id (str): A schedule's ID: `sch_` and a UUIDv7.
        note (str): What a person says: at least one non-blank character.
        next_at (datetime.datetime): When it fires next.
        ends_at (datetime.datetime): When it ends at the latest: its creator's grant for its firings ends
            then, and it fires no more.
        created_at (datetime.datetime):
        cron (str | Unset): A cron of five fields (minute, hour, day of month, month, day of week).
        timezone (str | Unset): An IANA time zone, in which the cron's times are read.
    """

    id: str
    note: str
    next_at: datetime.datetime
    ends_at: datetime.datetime
    created_at: datetime.datetime
    cron: str | Unset = UNSET
    timezone: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        note = self.note

        next_at = self.next_at.isoformat()

        ends_at = self.ends_at.isoformat()

        created_at = self.created_at.isoformat()

        cron = self.cron

        timezone = self.timezone

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "note": note,
                "nextAt": next_at,
                "endsAt": ends_at,
                "createdAt": created_at,
            }
        )
        if cron is not UNSET:
            field_dict["cron"] = cron
        if timezone is not UNSET:
            field_dict["timezone"] = timezone

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        note = d.pop("note")

        next_at = datetime.datetime.fromisoformat(d.pop("nextAt"))

        ends_at = datetime.datetime.fromisoformat(d.pop("endsAt"))

        created_at = datetime.datetime.fromisoformat(d.pop("createdAt"))

        cron = d.pop("cron", UNSET)

        timezone = d.pop("timezone", UNSET)

        schedule = cls(
            id=id,
            note=note,
            next_at=next_at,
            ends_at=ends_at,
            created_at=created_at,
            cron=cron,
            timezone=timezone,
        )

        schedule.additional_properties = d
        return schedule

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
