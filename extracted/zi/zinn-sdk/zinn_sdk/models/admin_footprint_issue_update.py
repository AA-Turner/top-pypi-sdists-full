from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_footprint_issue_update_state import AdminFootprintIssueUpdateState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminFootprintIssueUpdate")


@_attrs_define
class AdminFootprintIssueUpdate:
    """
    Attributes:
        state (AdminFootprintIssueUpdateState | Unset):
        note (str | Unset):
    """

    state: AdminFootprintIssueUpdateState | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state: str | Unset = UNSET
        if not isinstance(self.state, Unset):
            state = self.state.value

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if state is not UNSET:
            field_dict["state"] = state
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _state = d.pop("state", UNSET)
        state: AdminFootprintIssueUpdateState | Unset
        if isinstance(_state, Unset):
            state = UNSET
        else:
            state = AdminFootprintIssueUpdateState(_state)

        note = d.pop("note", UNSET)

        admin_footprint_issue_update = cls(
            state=state,
            note=note,
        )

        admin_footprint_issue_update.additional_properties = d
        return admin_footprint_issue_update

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
