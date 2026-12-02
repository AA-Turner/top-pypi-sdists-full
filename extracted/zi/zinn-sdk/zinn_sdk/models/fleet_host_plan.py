from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.fleet_host_plan_consecutive_failures import FleetHostPlanConsecutiveFailures
    from ..models.fleet_last_apply import FleetLastApply
    from ..models.fleet_pending_update import FleetPendingUpdate


T = TypeVar("T", bound="FleetHostPlan")


@_attrs_define
class FleetHostPlan:
    """How far behind one box is, and what the wave will do about it next.

    Attributes:
        hostname (str):
        worker_id (UUID):
        pending_count (int | None): Components this box reported it could install. **Null means never measured** — the
            box has not returned an update check the engine could read — which is not the same as 0 and must not render as
            it. Both states were live on the same two-box fleet on 2026-09-12.
        pending (list[FleetPendingUpdate]):
        checked_at (datetime.datetime | None):
        restorable (bool): False means the wave will step over this box for ever: an upgrade may not start without a
            one-click way back, so a box with no recorded restore point is skipped on every tick, silently, at any cadence.
        consecutive_failures (FleetHostPlanConsecutiveFailures): Action to consecutive failed applies, newest-first,
            clearing on the first success. A count over a window would stay elevated after the fix and be ignored.
        last_applies (list[FleetLastApply]):
        is_next (bool): True for the one box the wave would touch on the next tick.
    """

    hostname: str
    worker_id: UUID
    pending_count: int | None
    pending: list[FleetPendingUpdate]
    checked_at: datetime.datetime | None
    restorable: bool
    consecutive_failures: FleetHostPlanConsecutiveFailures
    last_applies: list[FleetLastApply]
    is_next: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        worker_id = str(self.worker_id)

        pending_count: int | None
        pending_count = self.pending_count

        pending = []
        for pending_item_data in self.pending:
            pending_item = pending_item_data.to_dict()
            pending.append(pending_item)

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        restorable = self.restorable

        consecutive_failures = self.consecutive_failures.to_dict()

        last_applies = []
        for last_applies_item_data in self.last_applies:
            last_applies_item = last_applies_item_data.to_dict()
            last_applies.append(last_applies_item)

        is_next = self.is_next

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "worker_id": worker_id,
                "pending_count": pending_count,
                "pending": pending,
                "checked_at": checked_at,
                "restorable": restorable,
                "consecutive_failures": consecutive_failures,
                "last_applies": last_applies,
                "is_next": is_next,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.fleet_host_plan_consecutive_failures import FleetHostPlanConsecutiveFailures  # noqa: PLC0415
        from ..models.fleet_last_apply import FleetLastApply  # noqa: PLC0415
        from ..models.fleet_pending_update import FleetPendingUpdate  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        worker_id = UUID(d.pop("worker_id"))

        def _parse_pending_count(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        pending_count = _parse_pending_count(d.pop("pending_count"))

        pending = []
        _pending = d.pop("pending")
        for pending_item_data in _pending:
            pending_item = FleetPendingUpdate.from_dict(pending_item_data)

            pending.append(pending_item)

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        restorable = d.pop("restorable")

        consecutive_failures = FleetHostPlanConsecutiveFailures.from_dict(d.pop("consecutive_failures"))

        last_applies = []
        _last_applies = d.pop("last_applies")
        for last_applies_item_data in _last_applies:
            last_applies_item = FleetLastApply.from_dict(last_applies_item_data)

            last_applies.append(last_applies_item)

        is_next = d.pop("is_next")

        fleet_host_plan = cls(
            hostname=hostname,
            worker_id=worker_id,
            pending_count=pending_count,
            pending=pending,
            checked_at=checked_at,
            restorable=restorable,
            consecutive_failures=consecutive_failures,
            last_applies=last_applies,
            is_next=is_next,
        )

        fleet_host_plan.additional_properties = d
        return fleet_host_plan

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
