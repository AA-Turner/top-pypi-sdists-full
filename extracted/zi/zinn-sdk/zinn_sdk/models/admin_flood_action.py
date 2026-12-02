from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_flood_action_trigger import AdminFloodActionTrigger
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminFloodAction")


@_attrs_define
class AdminFloodAction:
    """One automatic flood protection (s1014 L04).

    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        domain (str):  Example: example.com.
        box (str):  Example: zinn-worker-ash-1.
        trigger (AdminFloodActionTrigger):
        reason (str):  Example: 510 req/s for 2 passes.
        started_at (datetime.datetime):
        hold_until (datetime.datetime):
        peak_rps (float):  Example: 510.2.
        last_rps (float):  Example: 12.0.
        recurrence (int):  Example: 0.
        origin_challenge (bool):
        edge_challenge (bool):
        ua_off_seen (int):  Example: 0.
        customer_notified (bool):
        loud_at (datetime.datetime | None | Unset):
        lifted_at (datetime.datetime | None | Unset):
        lift_reason (str | Unset):
        edge_checked_at (datetime.datetime | None | Unset):
        edge_error (str | Unset):
    """

    id: UUID
    org_id: UUID
    site_id: UUID
    domain: str
    box: str
    trigger: AdminFloodActionTrigger
    reason: str
    started_at: datetime.datetime
    hold_until: datetime.datetime
    peak_rps: float
    last_rps: float
    recurrence: int
    origin_challenge: bool
    edge_challenge: bool
    ua_off_seen: int
    customer_notified: bool
    loud_at: datetime.datetime | None | Unset = UNSET
    lifted_at: datetime.datetime | None | Unset = UNSET
    lift_reason: str | Unset = UNSET
    edge_checked_at: datetime.datetime | None | Unset = UNSET
    edge_error: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        site_id = str(self.site_id)

        domain = self.domain

        box = self.box

        trigger = self.trigger.value

        reason = self.reason

        started_at = self.started_at.isoformat()

        hold_until = self.hold_until.isoformat()

        peak_rps = self.peak_rps

        last_rps = self.last_rps

        recurrence = self.recurrence

        origin_challenge = self.origin_challenge

        edge_challenge = self.edge_challenge

        ua_off_seen = self.ua_off_seen

        customer_notified = self.customer_notified

        loud_at: None | str | Unset
        if isinstance(self.loud_at, Unset):
            loud_at = UNSET
        elif isinstance(self.loud_at, datetime.datetime):
            loud_at = self.loud_at.isoformat()
        else:
            loud_at = self.loud_at

        lifted_at: None | str | Unset
        if isinstance(self.lifted_at, Unset):
            lifted_at = UNSET
        elif isinstance(self.lifted_at, datetime.datetime):
            lifted_at = self.lifted_at.isoformat()
        else:
            lifted_at = self.lifted_at

        lift_reason = self.lift_reason

        edge_checked_at: None | str | Unset
        if isinstance(self.edge_checked_at, Unset):
            edge_checked_at = UNSET
        elif isinstance(self.edge_checked_at, datetime.datetime):
            edge_checked_at = self.edge_checked_at.isoformat()
        else:
            edge_checked_at = self.edge_checked_at

        edge_error = self.edge_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "site_id": site_id,
                "domain": domain,
                "box": box,
                "trigger": trigger,
                "reason": reason,
                "started_at": started_at,
                "hold_until": hold_until,
                "peak_rps": peak_rps,
                "last_rps": last_rps,
                "recurrence": recurrence,
                "origin_challenge": origin_challenge,
                "edge_challenge": edge_challenge,
                "ua_off_seen": ua_off_seen,
                "customer_notified": customer_notified,
            }
        )
        if loud_at is not UNSET:
            field_dict["loud_at"] = loud_at
        if lifted_at is not UNSET:
            field_dict["lifted_at"] = lifted_at
        if lift_reason is not UNSET:
            field_dict["lift_reason"] = lift_reason
        if edge_checked_at is not UNSET:
            field_dict["edge_checked_at"] = edge_checked_at
        if edge_error is not UNSET:
            field_dict["edge_error"] = edge_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        site_id = UUID(d.pop("site_id"))

        domain = d.pop("domain")

        box = d.pop("box")

        trigger = AdminFloodActionTrigger(d.pop("trigger"))

        reason = d.pop("reason")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        hold_until = datetime.datetime.fromisoformat(d.pop("hold_until"))

        peak_rps = d.pop("peak_rps")

        last_rps = d.pop("last_rps")

        recurrence = d.pop("recurrence")

        origin_challenge = d.pop("origin_challenge")

        edge_challenge = d.pop("edge_challenge")

        ua_off_seen = d.pop("ua_off_seen")

        customer_notified = d.pop("customer_notified")

        def _parse_loud_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                loud_at_type_0 = datetime.datetime.fromisoformat(data)

                return loud_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        loud_at = _parse_loud_at(d.pop("loud_at", UNSET))

        def _parse_lifted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                lifted_at_type_0 = datetime.datetime.fromisoformat(data)

                return lifted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        lifted_at = _parse_lifted_at(d.pop("lifted_at", UNSET))

        lift_reason = d.pop("lift_reason", UNSET)

        def _parse_edge_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                edge_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return edge_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        edge_checked_at = _parse_edge_checked_at(d.pop("edge_checked_at", UNSET))

        edge_error = d.pop("edge_error", UNSET)

        admin_flood_action = cls(
            id=id,
            org_id=org_id,
            site_id=site_id,
            domain=domain,
            box=box,
            trigger=trigger,
            reason=reason,
            started_at=started_at,
            hold_until=hold_until,
            peak_rps=peak_rps,
            last_rps=last_rps,
            recurrence=recurrence,
            origin_challenge=origin_challenge,
            edge_challenge=edge_challenge,
            ua_off_seen=ua_off_seen,
            customer_notified=customer_notified,
            loud_at=loud_at,
            lifted_at=lifted_at,
            lift_reason=lift_reason,
            edge_checked_at=edge_checked_at,
            edge_error=edge_error,
        )

        admin_flood_action.additional_properties = d
        return admin_flood_action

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
