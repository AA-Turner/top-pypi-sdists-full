from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ManagedDatabaseEngineVersion")


@_attrs_define
class ManagedDatabaseEngineVersion:
    """
    Attributes:
        major (int):
        label (str):  Example: PostgreSQL 18.
        end_of_life (datetime.date): When upstream stops patching this major. Published so a customer can see what they
            are choosing rather than discovering it later.
    """

    major: int
    label: str
    end_of_life: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        major = self.major

        label = self.label

        end_of_life = self.end_of_life.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "major": major,
                "label": label,
                "end_of_life": end_of_life,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        major = d.pop("major")

        label = d.pop("label")

        end_of_life = datetime.date.fromisoformat(d.pop("end_of_life"))

        managed_database_engine_version = cls(
            major=major,
            label=label,
            end_of_life=end_of_life,
        )

        managed_database_engine_version.additional_properties = d
        return managed_database_engine_version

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
