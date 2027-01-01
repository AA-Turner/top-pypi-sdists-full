from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, BinaryIO, TextIO, TYPE_CHECKING, Generator

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

from ..models.schedule_run_status import ScheduleRunStatus
from ..types import UNSET, Unset
from typing import cast
import datetime






T = TypeVar("T", bound="ScheduleRun")



@_attrs_define
class ScheduleRun:
    """ 
        Attributes:
            id (int):
            status (ScheduleRunStatus):
            url (str): The run's page on the forge.
            commit (str):
            started_at (datetime.datetime | None):
            finished_at (datetime.datetime | None):
            branch (str | Unset): The branch a run by hand ran on, always the default branch. Set on
                `lastRunByHand` only.
     """

    id: int
    status: ScheduleRunStatus
    url: str
    commit: str
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    branch: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)





    def to_dict(self) -> dict[str, Any]:
        id = self.id

        status = self.status.value

        url = self.url

        commit = self.commit

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        branch = self.branch


        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({
            "id": id,
            "status": status,
            "url": url,
            "commit": commit,
            "startedAt": started_at,
            "finishedAt": finished_at,
        })
        if branch is not UNSET:
            field_dict["branch"] = branch

        return field_dict



    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        status = ScheduleRunStatus(d.pop("status"))




        url = d.pop("url")

        commit = d.pop("commit")

        def _parse_started_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)



                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        started_at = _parse_started_at(d.pop("startedAt"))


        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)



                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finishedAt"))


        branch = d.pop("branch", UNSET)

        schedule_run = cls(
            id=id,
            status=status,
            url=url,
            commit=commit,
            started_at=started_at,
            finished_at=finished_at,
            branch=branch,
        )


        schedule_run.additional_properties = d
        return schedule_run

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
