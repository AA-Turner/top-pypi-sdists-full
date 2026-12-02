from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_recovery_action import SiteRecoveryAction

T = TypeVar("T", bound="SiteRecoveryRun")


@_attrs_define
class SiteRecoveryRun:
    """
    Attributes:
        action (SiteRecoveryAction):
        workflow_id (str):
        status (str): Temporal's own status name — RUNNING, COMPLETED, FAILED, TERMINATED, TIMED_OUT, CANCELED.
        started_at (datetime.datetime | None):
        closed_at (datetime.datetime | None):
        result (str): The workflow's return value, `""` while running. A certificate re-issue answers `issued`,
            `already_covered`, `deferred`, `skipped` or `failed`; a converge answers `converged`, `unchanged`, `unsupported`
            or `failed`.
    """

    action: SiteRecoveryAction
    workflow_id: str
    status: str
    started_at: datetime.datetime | None
    closed_at: datetime.datetime | None
    result: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        workflow_id = self.workflow_id

        status = self.status

        started_at: None | str
        if isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        closed_at: None | str
        if isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        result = self.result

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
                "workflowId": workflow_id,
                "status": status,
                "startedAt": started_at,
                "closedAt": closed_at,
                "result": result,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = SiteRecoveryAction(d.pop("action"))

        workflow_id = d.pop("workflowId")

        status = d.pop("status")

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

        closed_at = _parse_closed_at(d.pop("closedAt"))

        result = d.pop("result")

        site_recovery_run = cls(
            action=action,
            workflow_id=workflow_id,
            status=status,
            started_at=started_at,
            closed_at=closed_at,
            result=result,
        )

        site_recovery_run.additional_properties = d
        return site_recovery_run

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
