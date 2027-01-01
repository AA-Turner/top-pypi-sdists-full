from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..types import UNSET, Unset






T = TypeVar("T", bound="ScheduleLine")



@_attrs_define
class ScheduleLine:
    """ 
        Attributes:
            cron (str):
            timezone (str | Unset): The IANA time zone the line names. Absent means UTC.
            error (str | Unset): Why the line's next time can't be given: it can't be read, or it
                is a Forgejo `@every` interval. Absent otherwise.
     """

    cron: str
    timezone: str | Unset = UNSET
    error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        cron = self.cron

        timezone = self.timezone

        error = self.error


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "cron": cron,
        })
        if timezone is not UNSET:
            field_dict["timezone"] = timezone
        if error is not UNSET:
            field_dict["error"] = error

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        cron = d.pop("cron")

        timezone = d.pop("timezone", UNSET)

        error = d.pop("error", UNSET)

        schedule_line = cls(
            cron=cron,
            timezone=timezone,
            error=error,
        )


        schedule_line.additional_properties = d
        return schedule_line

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
