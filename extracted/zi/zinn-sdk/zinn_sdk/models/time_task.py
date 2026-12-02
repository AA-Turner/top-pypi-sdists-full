from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="TimeTask")


@_attrs_define
class TimeTask:
    """
    Attributes:
        id (UUID):
        project_id (UUID):
        name (str):
        archived (bool):
        fixed_price_billed (bool): Whether this task's FIXED price has already been invoiced. Surfaced so the screen can
            say "already billed" rather than showing further hours on it as free work.
    """

    id: UUID
    project_id: UUID
    name: str
    archived: bool
    fixed_price_billed: bool

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        project_id = str(self.project_id)

        name = self.name

        archived = self.archived

        fixed_price_billed = self.fixed_price_billed

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "project_id": project_id,
                "name": name,
                "archived": archived,
                "fixed_price_billed": fixed_price_billed,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        project_id = UUID(d.pop("project_id"))

        name = d.pop("name")

        archived = d.pop("archived")

        fixed_price_billed = d.pop("fixed_price_billed")

        time_task = cls(
            id=id,
            project_id=project_id,
            name=name,
            archived=archived,
            fixed_price_billed=fixed_price_billed,
        )

        return time_task
