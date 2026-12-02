from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.htaccess_case_state import HtaccessCaseState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.htaccess_case_events_item import HtaccessCaseEventsItem


T = TypeVar("T", bound="HtaccessCase")


@_attrs_define
class HtaccessCase:
    """One oversized site-root `.htaccess` (docs/1252 §2). `notified` (customer e-mailed, `deadlineAt` set) → `suspended`
    (still over after the deadline; `holdsSuspension` says this case is what holds the site) → `lifted` / `fixed`;
    `dismissed` by staff.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            state (HtaccessCaseState):
            org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            domain (str | Unset):
            size_bytes (int | Unset):
            peak_bytes (int | Unset):
            rewrite_rules (int | Unset):
            measured_at (datetime.datetime | None | Unset):
            opened_at (datetime.datetime | None | Unset):
            deadline_at (datetime.datetime | None | Unset):
            suspended_at (datetime.datetime | None | Unset):
            closed_at (datetime.datetime | None | Unset):
            holds_suspension (bool | Unset):
            exempt_until (datetime.datetime | None | Unset):
            dry_run (bool | Unset):
            events (list[HtaccessCaseEventsItem] | Unset):
    """

    id: UUID
    site_id: UUID
    state: HtaccessCaseState
    org_id: UUID | Unset = UNSET
    domain: str | Unset = UNSET
    size_bytes: int | Unset = UNSET
    peak_bytes: int | Unset = UNSET
    rewrite_rules: int | Unset = UNSET
    measured_at: datetime.datetime | None | Unset = UNSET
    opened_at: datetime.datetime | None | Unset = UNSET
    deadline_at: datetime.datetime | None | Unset = UNSET
    suspended_at: datetime.datetime | None | Unset = UNSET
    closed_at: datetime.datetime | None | Unset = UNSET
    holds_suspension: bool | Unset = UNSET
    exempt_until: datetime.datetime | None | Unset = UNSET
    dry_run: bool | Unset = UNSET
    events: list[HtaccessCaseEventsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        state = self.state.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        domain = self.domain

        size_bytes = self.size_bytes

        peak_bytes = self.peak_bytes

        rewrite_rules = self.rewrite_rules

        measured_at: None | str | Unset
        if isinstance(self.measured_at, Unset):
            measured_at = UNSET
        elif isinstance(self.measured_at, datetime.datetime):
            measured_at = self.measured_at.isoformat()
        else:
            measured_at = self.measured_at

        opened_at: None | str | Unset
        if isinstance(self.opened_at, Unset):
            opened_at = UNSET
        elif isinstance(self.opened_at, datetime.datetime):
            opened_at = self.opened_at.isoformat()
        else:
            opened_at = self.opened_at

        deadline_at: None | str | Unset
        if isinstance(self.deadline_at, Unset):
            deadline_at = UNSET
        elif isinstance(self.deadline_at, datetime.datetime):
            deadline_at = self.deadline_at.isoformat()
        else:
            deadline_at = self.deadline_at

        suspended_at: None | str | Unset
        if isinstance(self.suspended_at, Unset):
            suspended_at = UNSET
        elif isinstance(self.suspended_at, datetime.datetime):
            suspended_at = self.suspended_at.isoformat()
        else:
            suspended_at = self.suspended_at

        closed_at: None | str | Unset
        if isinstance(self.closed_at, Unset):
            closed_at = UNSET
        elif isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        holds_suspension = self.holds_suspension

        exempt_until: None | str | Unset
        if isinstance(self.exempt_until, Unset):
            exempt_until = UNSET
        elif isinstance(self.exempt_until, datetime.datetime):
            exempt_until = self.exempt_until.isoformat()
        else:
            exempt_until = self.exempt_until

        dry_run = self.dry_run

        events: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.events, Unset):
            events = []
            for events_item_data in self.events:
                events_item = events_item_data.to_dict()
                events.append(events_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "siteId": site_id,
                "state": state,
            }
        )
        if org_id is not UNSET:
            field_dict["orgId"] = org_id
        if domain is not UNSET:
            field_dict["domain"] = domain
        if size_bytes is not UNSET:
            field_dict["sizeBytes"] = size_bytes
        if peak_bytes is not UNSET:
            field_dict["peakBytes"] = peak_bytes
        if rewrite_rules is not UNSET:
            field_dict["rewriteRules"] = rewrite_rules
        if measured_at is not UNSET:
            field_dict["measuredAt"] = measured_at
        if opened_at is not UNSET:
            field_dict["openedAt"] = opened_at
        if deadline_at is not UNSET:
            field_dict["deadlineAt"] = deadline_at
        if suspended_at is not UNSET:
            field_dict["suspendedAt"] = suspended_at
        if closed_at is not UNSET:
            field_dict["closedAt"] = closed_at
        if holds_suspension is not UNSET:
            field_dict["holdsSuspension"] = holds_suspension
        if exempt_until is not UNSET:
            field_dict["exemptUntil"] = exempt_until
        if dry_run is not UNSET:
            field_dict["dryRun"] = dry_run
        if events is not UNSET:
            field_dict["events"] = events

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.htaccess_case_events_item import HtaccessCaseEventsItem  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("siteId"))

        state = HtaccessCaseState(d.pop("state"))

        _org_id = d.pop("orgId", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        domain = d.pop("domain", UNSET)

        size_bytes = d.pop("sizeBytes", UNSET)

        peak_bytes = d.pop("peakBytes", UNSET)

        rewrite_rules = d.pop("rewriteRules", UNSET)

        def _parse_measured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                measured_at_type_0 = datetime.datetime.fromisoformat(data)

                return measured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        measured_at = _parse_measured_at(d.pop("measuredAt", UNSET))

        def _parse_opened_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                opened_at_type_0 = datetime.datetime.fromisoformat(data)

                return opened_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        opened_at = _parse_opened_at(d.pop("openedAt", UNSET))

        def _parse_deadline_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                deadline_at_type_0 = datetime.datetime.fromisoformat(data)

                return deadline_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        deadline_at = _parse_deadline_at(d.pop("deadlineAt", UNSET))

        def _parse_suspended_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                suspended_at_type_0 = datetime.datetime.fromisoformat(data)

                return suspended_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        suspended_at = _parse_suspended_at(d.pop("suspendedAt", UNSET))

        def _parse_closed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        closed_at = _parse_closed_at(d.pop("closedAt", UNSET))

        holds_suspension = d.pop("holdsSuspension", UNSET)

        def _parse_exempt_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                exempt_until_type_0 = datetime.datetime.fromisoformat(data)

                return exempt_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        exempt_until = _parse_exempt_until(d.pop("exemptUntil", UNSET))

        dry_run = d.pop("dryRun", UNSET)

        _events = d.pop("events", UNSET)
        events: list[HtaccessCaseEventsItem] | Unset = UNSET
        if _events is not UNSET:
            events = []
            for events_item_data in _events:
                events_item = HtaccessCaseEventsItem.from_dict(events_item_data)

                events.append(events_item)

        htaccess_case = cls(
            id=id,
            site_id=site_id,
            state=state,
            org_id=org_id,
            domain=domain,
            size_bytes=size_bytes,
            peak_bytes=peak_bytes,
            rewrite_rules=rewrite_rules,
            measured_at=measured_at,
            opened_at=opened_at,
            deadline_at=deadline_at,
            suspended_at=suspended_at,
            closed_at=closed_at,
            holds_suspension=holds_suspension,
            exempt_until=exempt_until,
            dry_run=dry_run,
            events=events,
        )

        htaccess_case.additional_properties = d
        return htaccess_case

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
