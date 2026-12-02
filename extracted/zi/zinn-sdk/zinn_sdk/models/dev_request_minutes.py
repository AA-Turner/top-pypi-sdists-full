from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="DevRequestMinutes")


@_attrs_define
class DevRequestMinutes:
    """
    Attributes:
        minutes (int):
        note (str):
    """

    minutes: int
    note: str

    def to_dict(self) -> dict[str, Any]:
        minutes = self.minutes

        note = self.note

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "minutes": minutes,
                "note": note,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        minutes = d.pop("minutes")

        note = d.pop("note")

        dev_request_minutes = cls(
            minutes=minutes,
            note=note,
        )

        return dev_request_minutes
