from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RunningTimer")


@_attrs_define
class RunningTimer:
    """
    Attributes:
        id (UUID):
        project_id (UUID):
        project_name (str):
        billable (bool):
        started_at (datetime.datetime):
        elapsed_seconds (int):
        task_id (None | Unset | UUID):
        board_card_id (None | Unset | UUID):
        description (str | Unset):
    """

    id: UUID
    project_id: UUID
    project_name: str
    billable: bool
    started_at: datetime.datetime
    elapsed_seconds: int
    task_id: None | Unset | UUID = UNSET
    board_card_id: None | Unset | UUID = UNSET
    description: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        project_id = str(self.project_id)

        project_name = self.project_name

        billable = self.billable

        started_at = self.started_at.isoformat()

        elapsed_seconds = self.elapsed_seconds

        task_id: None | str | Unset
        if isinstance(self.task_id, Unset):
            task_id = UNSET
        elif isinstance(self.task_id, UUID):
            task_id = str(self.task_id)
        else:
            task_id = self.task_id

        board_card_id: None | str | Unset
        if isinstance(self.board_card_id, Unset):
            board_card_id = UNSET
        elif isinstance(self.board_card_id, UUID):
            board_card_id = str(self.board_card_id)
        else:
            board_card_id = self.board_card_id

        description = self.description

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "project_id": project_id,
                "project_name": project_name,
                "billable": billable,
                "started_at": started_at,
                "elapsed_seconds": elapsed_seconds,
            }
        )
        if task_id is not UNSET:
            field_dict["task_id"] = task_id
        if board_card_id is not UNSET:
            field_dict["board_card_id"] = board_card_id
        if description is not UNSET:
            field_dict["description"] = description

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        project_id = UUID(d.pop("project_id"))

        project_name = d.pop("project_name")

        billable = d.pop("billable")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        elapsed_seconds = d.pop("elapsed_seconds")

        def _parse_task_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                task_id_type_0 = UUID(data)

                return task_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        task_id = _parse_task_id(d.pop("task_id", UNSET))

        def _parse_board_card_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                board_card_id_type_0 = UUID(data)

                return board_card_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        board_card_id = _parse_board_card_id(d.pop("board_card_id", UNSET))

        description = d.pop("description", UNSET)

        running_timer = cls(
            id=id,
            project_id=project_id,
            project_name=project_name,
            billable=billable,
            started_at=started_at,
            elapsed_seconds=elapsed_seconds,
            task_id=task_id,
            board_card_id=board_card_id,
            description=description,
        )

        return running_timer
