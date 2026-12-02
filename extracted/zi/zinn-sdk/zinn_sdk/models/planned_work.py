from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PlannedWork")


@_attrs_define
class PlannedWork:
    """
    Attributes:
        id (UUID):
        starts_at (datetime.datetime):
        ends_at (datetime.datetime):
        title (str):
        scope (str):
        recorded_by (str):
    """

    id: UUID
    starts_at: datetime.datetime
    ends_at: datetime.datetime
    title: str
    scope: str
    recorded_by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        starts_at = self.starts_at.isoformat()

        ends_at = self.ends_at.isoformat()

        title = self.title

        scope = self.scope

        recorded_by = self.recorded_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "title": title,
                "scope": scope,
                "recorded_by": recorded_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        starts_at = datetime.datetime.fromisoformat(d.pop("starts_at"))

        ends_at = datetime.datetime.fromisoformat(d.pop("ends_at"))

        title = d.pop("title")

        scope = d.pop("scope")

        recorded_by = d.pop("recorded_by")

        planned_work = cls(
            id=id,
            starts_at=starts_at,
            ends_at=ends_at,
            title=title,
            scope=scope,
            recorded_by=recorded_by,
        )

        planned_work.additional_properties = d
        return planned_work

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
