from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeEntryCreate")


@_attrs_define
class TimeEntryCreate:
    """
    Attributes:
        project_id (UUID):
        work_date (datetime.date):
        minutes (int):
        task_id (None | Unset | UUID):
        board_card_id (None | Unset | UUID): A live Boards card in the project's own organisation.
        description (str | Unset):
        billable (bool | Unset):  Default: True.
        user_id (None | Unset | UUID): Log on somebody else's behalf. Requires `agency.time.manage`; without it a caller
            may only log their own time.
    """

    project_id: UUID
    work_date: datetime.date
    minutes: int
    task_id: None | Unset | UUID = UNSET
    board_card_id: None | Unset | UUID = UNSET
    description: str | Unset = UNSET
    billable: bool | Unset = True
    user_id: None | Unset | UUID = UNSET

    def to_dict(self) -> dict[str, Any]:
        project_id = str(self.project_id)

        work_date = self.work_date.isoformat()

        minutes = self.minutes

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

        user_id: None | str | Unset
        if isinstance(self.user_id, Unset):
            user_id = UNSET
        elif isinstance(self.user_id, UUID):
            user_id = str(self.user_id)
        else:
            user_id = self.user_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "project_id": project_id,
                "work_date": work_date,
                "minutes": minutes,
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
        if user_id is not UNSET:
            field_dict["user_id"] = user_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        project_id = UUID(d.pop("project_id"))

        work_date = datetime.date.fromisoformat(d.pop("work_date"))

        minutes = d.pop("minutes")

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

        def _parse_user_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                user_id_type_0 = UUID(data)

                return user_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        user_id = _parse_user_id(d.pop("user_id", UNSET))

        time_entry_create = cls(
            project_id=project_id,
            work_date=work_date,
            minutes=minutes,
            task_id=task_id,
            board_card_id=board_card_id,
            description=description,
            billable=billable,
            user_id=user_id,
        )

        return time_entry_create
