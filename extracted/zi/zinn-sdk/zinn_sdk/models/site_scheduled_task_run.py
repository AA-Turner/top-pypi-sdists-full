from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_scheduled_task_run_status import SiteScheduledTaskRunStatus
from ..models.site_scheduled_task_run_trigger import SiteScheduledTaskRunTrigger

T = TypeVar("T", bound="SiteScheduledTaskRun")


@_attrs_define
class SiteScheduledTaskRun:
    """
    Attributes:
        status (SiteScheduledTaskRunStatus):
        exit_code (int):
        started_at (datetime.datetime | None):
        finished_at (datetime.datetime | None):
        duration_seconds (int | None):
        trigger (SiteScheduledTaskRunTrigger):
        output (str): The first 1,000 and last 7,000 bytes of the run's output.
    """

    status: SiteScheduledTaskRunStatus
    exit_code: int
    started_at: datetime.datetime | None
    finished_at: datetime.datetime | None
    duration_seconds: int | None
    trigger: SiteScheduledTaskRunTrigger
    output: str

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        exit_code = self.exit_code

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

        duration_seconds: int | None
        duration_seconds = self.duration_seconds

        trigger = self.trigger.value

        output = self.output

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "status": status,
                "exit_code": exit_code,
                "started_at": started_at,
                "finished_at": finished_at,
                "duration_seconds": duration_seconds,
                "trigger": trigger,
                "output": output,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = SiteScheduledTaskRunStatus(d.pop("status"))

        exit_code = d.pop("exit_code")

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

        started_at = _parse_started_at(d.pop("started_at"))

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

        finished_at = _parse_finished_at(d.pop("finished_at"))

        def _parse_duration_seconds(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        duration_seconds = _parse_duration_seconds(d.pop("duration_seconds"))

        trigger = SiteScheduledTaskRunTrigger(d.pop("trigger"))

        output = d.pop("output")

        site_scheduled_task_run = cls(
            status=status,
            exit_code=exit_code,
            started_at=started_at,
            finished_at=finished_at,
            duration_seconds=duration_seconds,
            trigger=trigger,
            output=output,
        )

        return site_scheduled_task_run
