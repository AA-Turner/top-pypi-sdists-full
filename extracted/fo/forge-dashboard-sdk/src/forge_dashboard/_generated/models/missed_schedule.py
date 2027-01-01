from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from typing import cast
import datetime






T = TypeVar("T", bound="MissedSchedule")



@_attrs_define
class MissedSchedule:
    """ 
        Attributes:
            last_run_at (datetime.datetime | None): When the last scheduled run was made, null when there never was one.
            first_due_at (datetime.datetime): The oldest due time no run started for.
            due_count (int): How many times it was due since. Counting stops at 1000, so 1000
                means that many or more.
     """

    last_run_at: datetime.datetime | None
    first_due_at: datetime.datetime
    due_count: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        first_due_at = self.first_due_at.isoformat()

        due_count = self.due_count


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "lastRunAt": last_run_at,
            "firstDueAt": first_due_at,
            "dueCount": due_count,
        })

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        def _parse_last_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_run_at_type_0 = datetime.datetime.fromisoformat(data)



                return last_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_run_at = _parse_last_run_at(d.pop("lastRunAt"))


        first_due_at = datetime.datetime.fromisoformat(d.pop("firstDueAt"))




        due_count = d.pop("dueCount")

        missed_schedule = cls(
            last_run_at=last_run_at,
            first_due_at=first_due_at,
            due_count=due_count,
        )


        missed_schedule.additional_properties = d
        return missed_schedule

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
