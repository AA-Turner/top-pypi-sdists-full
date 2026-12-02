from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_footprint_issue_state import AdminFootprintIssueState
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminFootprintIssue")


@_attrs_define
class AdminFootprintIssue:
    """
    Attributes:
        code (str):
        state (AdminFootprintIssueState):
        note (str):
        customers (int): Organisations whose latest check shows it.
        sites (int): Distinct sites those checks name.
        sample (list[str]): Up to 20 of those sites.
        reopened (int): Times it was marked fixed and then found again.
        state_changed_by (str):
        first_seen_at (datetime.datetime | None | Unset):
        last_seen_at (datetime.datetime | None | Unset):
        state_changed_at (datetime.datetime | None | Unset):
    """

    code: str
    state: AdminFootprintIssueState
    note: str
    customers: int
    sites: int
    sample: list[str]
    reopened: int
    state_changed_by: str
    first_seen_at: datetime.datetime | None | Unset = UNSET
    last_seen_at: datetime.datetime | None | Unset = UNSET
    state_changed_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        state = self.state.value

        note = self.note

        customers = self.customers

        sites = self.sites

        sample = self.sample

        reopened = self.reopened

        state_changed_by = self.state_changed_by

        first_seen_at: None | str | Unset
        if isinstance(self.first_seen_at, Unset):
            first_seen_at = UNSET
        elif isinstance(self.first_seen_at, datetime.datetime):
            first_seen_at = self.first_seen_at.isoformat()
        else:
            first_seen_at = self.first_seen_at

        last_seen_at: None | str | Unset
        if isinstance(self.last_seen_at, Unset):
            last_seen_at = UNSET
        elif isinstance(self.last_seen_at, datetime.datetime):
            last_seen_at = self.last_seen_at.isoformat()
        else:
            last_seen_at = self.last_seen_at

        state_changed_at: None | str | Unset
        if isinstance(self.state_changed_at, Unset):
            state_changed_at = UNSET
        elif isinstance(self.state_changed_at, datetime.datetime):
            state_changed_at = self.state_changed_at.isoformat()
        else:
            state_changed_at = self.state_changed_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "state": state,
                "note": note,
                "customers": customers,
                "sites": sites,
                "sample": sample,
                "reopened": reopened,
                "state_changed_by": state_changed_by,
            }
        )
        if first_seen_at is not UNSET:
            field_dict["first_seen_at"] = first_seen_at
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at
        if state_changed_at is not UNSET:
            field_dict["state_changed_at"] = state_changed_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        state = AdminFootprintIssueState(d.pop("state"))

        note = d.pop("note")

        customers = d.pop("customers")

        sites = d.pop("sites")

        sample = cast(list[str], d.pop("sample"))

        reopened = d.pop("reopened")

        state_changed_by = d.pop("state_changed_by")

        def _parse_first_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_seen_at = _parse_first_seen_at(d.pop("first_seen_at", UNSET))

        def _parse_last_seen_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_seen_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_seen_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_seen_at = _parse_last_seen_at(d.pop("last_seen_at", UNSET))

        def _parse_state_changed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                state_changed_at_type_0 = datetime.datetime.fromisoformat(data)

                return state_changed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        state_changed_at = _parse_state_changed_at(d.pop("state_changed_at", UNSET))

        admin_footprint_issue = cls(
            code=code,
            state=state,
            note=note,
            customers=customers,
            sites=sites,
            sample=sample,
            reopened=reopened,
            state_changed_by=state_changed_by,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            state_changed_at=state_changed_at,
        )

        admin_footprint_issue.additional_properties = d
        return admin_footprint_issue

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
