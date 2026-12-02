from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_work_entry_input_kind import SeoWorkEntryInputKind

T = TypeVar("T", bound="SeoWorkEntryInput")


@_attrs_define
class SeoWorkEntryInput:
    """
    Attributes:
        id (str): The plugin's own stable id for this entry.
        kind (SeoWorkEntryInputKind):
        count (int):
        date (datetime.date): Within the last 400 days.
    """

    id: str
    kind: SeoWorkEntryInputKind
    count: int
    date: datetime.date
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        kind = self.kind.value

        count = self.count

        date = self.date.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "count": count,
                "date": date,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        kind = SeoWorkEntryInputKind(d.pop("kind"))

        count = d.pop("count")

        date = datetime.date.fromisoformat(d.pop("date"))

        seo_work_entry_input = cls(
            id=id,
            kind=kind,
            count=count,
            date=date,
        )

        seo_work_entry_input.additional_properties = d
        return seo_work_entry_input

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
