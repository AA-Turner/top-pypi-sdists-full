from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.workflow_status import WorkflowStatus

T = TypeVar("T", bound="WorkflowExecution")


@_attrs_define
class WorkflowExecution:
    """One Temporal workflow execution, projected for the staff console.

    Attributes:
        workflow_id (str):
        run_id (str):
        type_ (str): The workflow type name, e.g. `ProvisionSiteWorkflow`.
        status (WorkflowStatus): A Temporal execution's lifecycle state.
        task_queue (str):
        started_at (datetime.datetime):
        closed_at (datetime.datetime | None): `null` while the run is still open.
        history_length (int):
        attempt (int): Current attempt of a running execution — greater than 1 means it is retrying. Always `1` for a
            closed execution, which is not retrying.
        error (None | str): Failure message on a failed/terminated/timed-out run; `null` otherwise, and `null` too when
            the closing history event could not be read.
    """

    workflow_id: str
    run_id: str
    type_: str
    status: WorkflowStatus
    task_queue: str
    started_at: datetime.datetime
    closed_at: datetime.datetime | None
    history_length: int
    attempt: int
    error: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        workflow_id = self.workflow_id

        run_id = self.run_id

        type_ = self.type_

        status = self.status.value

        task_queue = self.task_queue

        started_at = self.started_at.isoformat()

        closed_at: None | str
        if isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        history_length = self.history_length

        attempt = self.attempt

        error: None | str
        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workflow_id": workflow_id,
                "run_id": run_id,
                "type": type_,
                "status": status,
                "task_queue": task_queue,
                "started_at": started_at,
                "closed_at": closed_at,
                "history_length": history_length,
                "attempt": attempt,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        workflow_id = d.pop("workflow_id")

        run_id = d.pop("run_id")

        type_ = d.pop("type")

        status = WorkflowStatus(d.pop("status"))

        task_queue = d.pop("task_queue")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        def _parse_closed_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        closed_at = _parse_closed_at(d.pop("closed_at"))

        history_length = d.pop("history_length")

        attempt = d.pop("attempt")

        def _parse_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        error = _parse_error(d.pop("error"))

        workflow_execution = cls(
            workflow_id=workflow_id,
            run_id=run_id,
            type_=type_,
            status=status,
            task_queue=task_queue,
            started_at=started_at,
            closed_at=closed_at,
            history_length=history_length,
            attempt=attempt,
            error=error,
        )

        workflow_execution.additional_properties = d
        return workflow_execution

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
