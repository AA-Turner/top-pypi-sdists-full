from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NewSchedule")


@_attrs_define
class NewSchedule:
    """A schedule to set: its note, and exactly one of `at` (once) or `cron` with
    its `timezone` (repeating, at most every 15 minutes).

        Attributes:
            note (str): What a person says: at least one non-blank character.
            at (datetime.datetime | Unset): Once, at this time, to come.
            cron (str | Unset): A cron of five fields (minute, hour, day of month, month, day of week).
            timezone (str | Unset): An IANA time zone, in which the cron's times are read.
    """

    note: str
    at: datetime.datetime | Unset = UNSET
    cron: str | Unset = UNSET
    timezone: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        note = self.note

        at: str | Unset = UNSET
        if not isinstance(self.at, Unset):
            at = self.at.isoformat()

        cron = self.cron

        timezone = self.timezone

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "note": note,
            }
        )
        if at is not UNSET:
            field_dict["at"] = at
        if cron is not UNSET:
            field_dict["cron"] = cron
        if timezone is not UNSET:
            field_dict["timezone"] = timezone

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        note = d.pop("note")

        _at = d.pop("at", UNSET)
        at: datetime.datetime | Unset
        if isinstance(_at, Unset):
            at = UNSET
        else:
            at = datetime.datetime.fromisoformat(_at)

        cron = d.pop("cron", UNSET)

        timezone = d.pop("timezone", UNSET)

        new_schedule = cls(
            note=note,
            at=at,
            cron=cron,
            timezone=timezone,
        )

        new_schedule.additional_properties = d
        return new_schedule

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
