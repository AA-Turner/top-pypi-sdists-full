from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="TimeTaskCreate")


@_attrs_define
class TimeTaskCreate:
    """
    Attributes:
        project_id (UUID):
        name (str):
    """

    project_id: UUID
    name: str

    def to_dict(self) -> dict[str, Any]:
        project_id = str(self.project_id)

        name = self.name

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "project_id": project_id,
                "name": name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        project_id = UUID(d.pop("project_id"))

        name = d.pop("name")

        time_task_create = cls(
            project_id=project_id,
            name=name,
        )

        return time_task_create
