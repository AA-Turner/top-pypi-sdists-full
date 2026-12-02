from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CodeCareAllowance")


@_attrs_define
class CodeCareAllowance:
    """
    Attributes:
        period_start (datetime.date):
        resets_on (datetime.date):
        included_minutes (int):
        used_minutes (int):
        reserved_minutes (int):
        left_minutes (int):
        frozen (bool): True while a fix invoice is unpaid or the account is not in good standing.
    """

    period_start: datetime.date
    resets_on: datetime.date
    included_minutes: int
    used_minutes: int
    reserved_minutes: int
    left_minutes: int
    frozen: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period_start = self.period_start.isoformat()

        resets_on = self.resets_on.isoformat()

        included_minutes = self.included_minutes

        used_minutes = self.used_minutes

        reserved_minutes = self.reserved_minutes

        left_minutes = self.left_minutes

        frozen = self.frozen

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period_start": period_start,
                "resets_on": resets_on,
                "included_minutes": included_minutes,
                "used_minutes": used_minutes,
                "reserved_minutes": reserved_minutes,
                "left_minutes": left_minutes,
                "frozen": frozen,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        period_start = datetime.date.fromisoformat(d.pop("period_start"))

        resets_on = datetime.date.fromisoformat(d.pop("resets_on"))

        included_minutes = d.pop("included_minutes")

        used_minutes = d.pop("used_minutes")

        reserved_minutes = d.pop("reserved_minutes")

        left_minutes = d.pop("left_minutes")

        frozen = d.pop("frozen")

        code_care_allowance = cls(
            period_start=period_start,
            resets_on=resets_on,
            included_minutes=included_minutes,
            used_minutes=used_minutes,
            reserved_minutes=reserved_minutes,
            left_minutes=left_minutes,
            frozen=frozen,
        )

        code_care_allowance.additional_properties = d
        return code_care_allowance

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
