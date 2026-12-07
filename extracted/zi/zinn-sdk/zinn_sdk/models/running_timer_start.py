from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="RunningTimerStart")


@_attrs_define
class RunningTimerStart:
    """
    Attributes:
        project_id (UUID):
        task_id (None | Unset | UUID):
        board_card_id (None | Unset | UUID):
        description (str | Unset):
        billable (bool | Unset):  Default: True.
    """

    project_id: UUID
    task_id: None | Unset | UUID = UNSET
    board_card_id: None | Unset | UUID = UNSET
    description: str | Unset = UNSET
    billable: bool | Unset = True

    def to_dict(self) -> dict[str, Any]:
        project_id = str(self.project_id)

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

        billable = self.billable

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "project_id": project_id,
            }
        )
        if task_id is not UNSET:
            field_dict["task_id"] = task_id
        if board_card_id is not UNSET:
            field_dict["board_card_id"] = board_card_id
        if description is not UNSET:
            field_dict["description"] = description
        if billable is not UNSET:
            field_dict["billable"] = billable

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        project_id = UUID(d.pop("project_id"))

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

        billable = d.pop("billable", UNSET)

        running_timer_start = cls(
            project_id=project_id,
            task_id=task_id,
            board_card_id=board_card_id,
            description=description,
            billable=billable,
        )

        return running_timer_start
