from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeEntryUpdate")


@_attrs_define
class TimeEntryUpdate:
    """
    Attributes:
        task_id (None | Unset | UUID):
        work_date (datetime.date | Unset):
        minutes (int | Unset):
        description (str | Unset):
        billable (bool | Unset):
    """

    task_id: None | Unset | UUID = UNSET
    work_date: datetime.date | Unset = UNSET
    minutes: int | Unset = UNSET
    description: str | Unset = UNSET
    billable: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        task_id: None | str | Unset
        if isinstance(self.task_id, Unset):
            task_id = UNSET
        elif isinstance(self.task_id, UUID):
            task_id = str(self.task_id)
        else:
            task_id = self.task_id

        work_date: str | Unset = UNSET
        if not isinstance(self.work_date, Unset):
            work_date = self.work_date.isoformat()

        minutes = self.minutes

        description = self.description

        billable = self.billable

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if task_id is not UNSET:
            field_dict["task_id"] = task_id
        if work_date is not UNSET:
            field_dict["work_date"] = work_date
        if minutes is not UNSET:
            field_dict["minutes"] = minutes
        if description is not UNSET:
            field_dict["description"] = description
        if billable is not UNSET:
            field_dict["billable"] = billable

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)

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

        _work_date = d.pop("work_date", UNSET)
        work_date: datetime.date | Unset
        if isinstance(_work_date, Unset):
            work_date = UNSET
        else:
            work_date = datetime.date.fromisoformat(_work_date)

        minutes = d.pop("minutes", UNSET)

        description = d.pop("description", UNSET)

        billable = d.pop("billable", UNSET)

        time_entry_update = cls(
            task_id=task_id,
            work_date=work_date,
            minutes=minutes,
            description=description,
            billable=billable,
        )

        return time_entry_update
