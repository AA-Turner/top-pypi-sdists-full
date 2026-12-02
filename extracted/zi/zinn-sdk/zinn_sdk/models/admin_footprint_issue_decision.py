from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_footprint_issue_decision_state import AdminFootprintIssueDecisionState

T = TypeVar("T", bound="AdminFootprintIssueDecision")


@_attrs_define
class AdminFootprintIssueDecision:
    """
    Attributes:
        code (str):
        state (AdminFootprintIssueDecisionState):
        note (str):
        state_changed_at (datetime.datetime):
        state_changed_by (str):
    """

    code: str
    state: AdminFootprintIssueDecisionState
    note: str
    state_changed_at: datetime.datetime
    state_changed_by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        state = self.state.value

        note = self.note

        state_changed_at = self.state_changed_at.isoformat()

        state_changed_by = self.state_changed_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "state": state,
                "note": note,
                "state_changed_at": state_changed_at,
                "state_changed_by": state_changed_by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        state = AdminFootprintIssueDecisionState(d.pop("state"))

        note = d.pop("note")

        state_changed_at = datetime.datetime.fromisoformat(d.pop("state_changed_at"))

        state_changed_by = d.pop("state_changed_by")

        admin_footprint_issue_decision = cls(
            code=code,
            state=state,
            note=note,
            state_changed_at=state_changed_at,
            state_changed_by=state_changed_by,
        )

        admin_footprint_issue_decision.additional_properties = d
        return admin_footprint_issue_decision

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
