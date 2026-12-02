from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.workflow_status import WorkflowStatus

T = TypeVar("T", bound="WorkflowSchedule")


@_attrs_define
class WorkflowSchedule:
    """One declared Temporal schedule and its recent-run health.

    Attributes:
        id (str): The schedule id, e.g. `zinn-fx-refresh`.
        workflow_type (str):
        spec (str): The schedule's timing as Temporal reports it — a cron expression where one is set, otherwise an
            interval.
        paused (bool):
        last_run_at (datetime.datetime | None):
        next_run_at (datetime.datetime | None):
        last_status (None | WorkflowStatus): Status of the most recent run, or `null` when there has been no run or the
            run history could not be read. Never defaulted to a success.
        recent_failures (int): Failed/terminated/timed-out runs among the most recent runs read. ⛔ Read it with
            `recent_runs` — alone it cannot be interpreted, because 8 failures is a healthy sweep having a bad week at 8 of
            200 and a dead feature at 8 of 8. ⛔ And meaningless entirely unless `runs_known` is true.
        recent_runs (int): How many recent runs `recent_failures` was counted out of — the denominator. At most ten
            (Temporal returns no more), fewer for a young schedule.

            ⛔ `0` is ambiguous on its own: it is returned both by a schedule that has genuinely never run and by one whose
            run history could not be read. Ask `runs_known` to tell those apart, and never render `0/0` as healthy.
        last_success_at (datetime.datetime | None): When this schedule last COMPLETED a run, or `null` if none of the
            recent runs succeeded.

            "Last run" and "last success" are different questions and only the second one is an emergency: a schedule that
            failed at 03:00 and succeeded at 02:00 is a retryable blip, while one that has not succeeded since Tuesday is an
            outage nobody has noticed. The console shows both, so the operator does not have to make that inference at 3am.
        last_failure_message (None | str): The failure text of the most recent failed run, or `null` when there is no
            recent failure or the closing history event could not be read. This is what makes a red row actionable rather
            than merely red — for the 29 batch workloads that used to be Kubernetes CronJobs it carries the tail of the
            pod's log.
        runs_known (bool): Whether the recent-run query actually returned. **`false` means nothing in `last_status`,
            `recent_failures`, `last_success_at` or `last_failure_message` was measured.**

            ⛔ This field exists because `recent_failures: 0` is returned both by a perfectly healthy schedule and by a
            visibility query that could not run (a namespace without the `TemporalScheduledById` search attribute, a
            permissions change, a transient Temporal error). The ambiguous value is the reassuring one, and a false all-
            clear is acted on by doing nothing — so the honest answer is a separate field, and the console renders `false`
            as "unknown", never as "ok".
    """

    id: str
    workflow_type: str
    spec: str
    paused: bool
    last_run_at: datetime.datetime | None
    next_run_at: datetime.datetime | None
    last_status: None | WorkflowStatus
    recent_failures: int
    recent_runs: int
    last_success_at: datetime.datetime | None
    last_failure_message: None | str
    runs_known: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        workflow_type = self.workflow_type

        spec = self.spec

        paused = self.paused

        last_run_at: None | str
        if isinstance(self.last_run_at, datetime.datetime):
            last_run_at = self.last_run_at.isoformat()
        else:
            last_run_at = self.last_run_at

        next_run_at: None | str
        if isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        last_status: None | str
        if isinstance(self.last_status, WorkflowStatus):
            last_status = self.last_status.value
        else:
            last_status = self.last_status

        recent_failures = self.recent_failures

        recent_runs = self.recent_runs

        last_success_at: None | str
        if isinstance(self.last_success_at, datetime.datetime):
            last_success_at = self.last_success_at.isoformat()
        else:
            last_success_at = self.last_success_at

        last_failure_message: None | str
        last_failure_message = self.last_failure_message

        runs_known = self.runs_known

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "workflow_type": workflow_type,
                "spec": spec,
                "paused": paused,
                "last_run_at": last_run_at,
                "next_run_at": next_run_at,
                "last_status": last_status,
                "recent_failures": recent_failures,
                "recent_runs": recent_runs,
                "last_success_at": last_success_at,
                "last_failure_message": last_failure_message,
                "runs_known": runs_known,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        workflow_type = d.pop("workflow_type")

        spec = d.pop("spec")

        paused = d.pop("paused")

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

        last_run_at = _parse_last_run_at(d.pop("last_run_at"))

        def _parse_next_run_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at"))

        def _parse_last_status(data: object) -> None | WorkflowStatus:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_status_type_1 = WorkflowStatus(data)

                return last_status_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | WorkflowStatus, data)

        last_status = _parse_last_status(d.pop("last_status"))

        recent_failures = d.pop("recent_failures")

        recent_runs = d.pop("recent_runs")

        def _parse_last_success_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_success_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_success_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_success_at = _parse_last_success_at(d.pop("last_success_at"))

        def _parse_last_failure_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        last_failure_message = _parse_last_failure_message(d.pop("last_failure_message"))

        runs_known = d.pop("runs_known")

        workflow_schedule = cls(
            id=id,
            workflow_type=workflow_type,
            spec=spec,
            paused=paused,
            last_run_at=last_run_at,
            next_run_at=next_run_at,
            last_status=last_status,
            recent_failures=recent_failures,
            recent_runs=recent_runs,
            last_success_at=last_success_at,
            last_failure_message=last_failure_message,
            runs_known=runs_known,
        )

        workflow_schedule.additional_properties = d
        return workflow_schedule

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
