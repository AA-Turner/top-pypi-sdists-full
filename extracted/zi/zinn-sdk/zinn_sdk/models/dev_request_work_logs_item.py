from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DevRequestWorkLogsItem")


@_attrs_define
class DevRequestWorkLogsItem:
    """
    Attributes:
        minutes (int | Unset):
        note (str | Unset):
        logged_at (datetime.datetime | Unset):
    """

    minutes: int | Unset = UNSET
    note: str | Unset = UNSET
    logged_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        minutes = self.minutes

        note = self.note

        logged_at: str | Unset = UNSET
        if not isinstance(self.logged_at, Unset):
            logged_at = self.logged_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if minutes is not UNSET:
            field_dict["minutes"] = minutes
        if note is not UNSET:
            field_dict["note"] = note
        if logged_at is not UNSET:
            field_dict["logged_at"] = logged_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        minutes = d.pop("minutes", UNSET)

        note = d.pop("note", UNSET)

        _logged_at = d.pop("logged_at", UNSET)
        logged_at: datetime.datetime | Unset
        if isinstance(_logged_at, Unset):
            logged_at = UNSET
        else:
            logged_at = datetime.datetime.fromisoformat(_logged_at)

        dev_request_work_logs_item = cls(
            minutes=minutes,
            note=note,
            logged_at=logged_at,
        )

        dev_request_work_logs_item.additional_properties = d
        return dev_request_work_logs_item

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
