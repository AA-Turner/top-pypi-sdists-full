from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="CodeCareCancelResult")


@_attrs_define
class CodeCareCancelResult:
    """
    Attributes:
        ends_on (datetime.date):
        min_term_ends_on (datetime.date):
    """

    ends_on: datetime.date
    min_term_ends_on: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ends_on = self.ends_on.isoformat()

        min_term_ends_on = self.min_term_ends_on.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ends_on": ends_on,
                "min_term_ends_on": min_term_ends_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ends_on = datetime.date.fromisoformat(d.pop("ends_on"))

        min_term_ends_on = datetime.date.fromisoformat(d.pop("min_term_ends_on"))

        code_care_cancel_result = cls(
            ends_on=ends_on,
            min_term_ends_on=min_term_ends_on,
        )

        code_care_cancel_result.additional_properties = d
        return code_care_cancel_result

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
