from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ManagedDatabaseOfferedVersion")


@_attrs_define
class ManagedDatabaseOfferedVersion:
    """
    Attributes:
        major (str): The engine's own version string — `"18"` for PostgreSQL, `"8.4"` for MySQL. Text, because MySQL's
            majors are dotted pairs whose two halves both carry meaning.
        label (str):
        end_of_life (datetime.date):
        past_upstream_eol (bool): True when upstream has already stopped patching this version and it is offered under a
            recorded carve-out (MySQL 8.0 today). ⛔ Surfaced rather than hidden: a customer choosing it is choosing a risk,
            and it is theirs to carry.
    """

    major: str
    label: str
    end_of_life: datetime.date
    past_upstream_eol: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        major = self.major

        label = self.label

        end_of_life = self.end_of_life.isoformat()

        past_upstream_eol = self.past_upstream_eol

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "major": major,
                "label": label,
                "end_of_life": end_of_life,
                "past_upstream_eol": past_upstream_eol,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        major = d.pop("major")

        label = d.pop("label")

        end_of_life = datetime.date.fromisoformat(d.pop("end_of_life"))

        past_upstream_eol = d.pop("past_upstream_eol")

        managed_database_offered_version = cls(
            major=major,
            label=label,
            end_of_life=end_of_life,
            past_upstream_eol=past_upstream_eol,
        )

        managed_database_offered_version.additional_properties = d
        return managed_database_offered_version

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
