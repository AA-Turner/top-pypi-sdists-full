from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.box_watch_health import BoxWatchHealth
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.box_watch_signals import BoxWatchSignals


T = TypeVar("T", bound="BoxWatch")


@_attrs_define
class BoxWatch:
    """
    Attributes:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hostname (str):
        health (BoxWatchHealth): `suspect` looks down but is not yet confirmed; `down` is confirmed (heartbeat stale,
            SSH and 443 silent over the policy's count and span).
        consecutive_down (int | Unset):
        first_down_at (datetime.datetime | None | Unset):
        last_observed_at (datetime.datetime | None | Unset):
        signals (BoxWatchSignals | Unset): The last reading — `heartbeat_age_s`, `heartbeat_stale`, `ssh`, `https`.
        hold_until (datetime.datetime | None | Unset):
        hold_reason (str | Unset):
    """

    worker_id: UUID
    hostname: str
    health: BoxWatchHealth
    consecutive_down: int | Unset = UNSET
    first_down_at: datetime.datetime | None | Unset = UNSET
    last_observed_at: datetime.datetime | None | Unset = UNSET
    signals: BoxWatchSignals | Unset = UNSET
    hold_until: datetime.datetime | None | Unset = UNSET
    hold_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        worker_id = str(self.worker_id)

        hostname = self.hostname

        health = self.health.value

        consecutive_down = self.consecutive_down

        first_down_at: None | str | Unset
        if isinstance(self.first_down_at, Unset):
            first_down_at = UNSET
        elif isinstance(self.first_down_at, datetime.datetime):
            first_down_at = self.first_down_at.isoformat()
        else:
            first_down_at = self.first_down_at

        last_observed_at: None | str | Unset
        if isinstance(self.last_observed_at, Unset):
            last_observed_at = UNSET
        elif isinstance(self.last_observed_at, datetime.datetime):
            last_observed_at = self.last_observed_at.isoformat()
        else:
            last_observed_at = self.last_observed_at

        signals: dict[str, Any] | Unset = UNSET
        if not isinstance(self.signals, Unset):
            signals = self.signals.to_dict()

        hold_until: None | str | Unset
        if isinstance(self.hold_until, Unset):
            hold_until = UNSET
        elif isinstance(self.hold_until, datetime.datetime):
            hold_until = self.hold_until.isoformat()
        else:
            hold_until = self.hold_until

        hold_reason = self.hold_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "workerId": worker_id,
                "hostname": hostname,
                "health": health,
            }
        )
        if consecutive_down is not UNSET:
            field_dict["consecutiveDown"] = consecutive_down
        if first_down_at is not UNSET:
            field_dict["firstDownAt"] = first_down_at
        if last_observed_at is not UNSET:
            field_dict["lastObservedAt"] = last_observed_at
        if signals is not UNSET:
            field_dict["signals"] = signals
        if hold_until is not UNSET:
            field_dict["holdUntil"] = hold_until
        if hold_reason is not UNSET:
            field_dict["holdReason"] = hold_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.box_watch_signals import BoxWatchSignals  # noqa: PLC0415

        d = dict(src_dict)
        worker_id = UUID(d.pop("workerId"))

        hostname = d.pop("hostname")

        health = BoxWatchHealth(d.pop("health"))

        consecutive_down = d.pop("consecutiveDown", UNSET)

        def _parse_first_down_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                first_down_at_type_0 = datetime.datetime.fromisoformat(data)

                return first_down_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        first_down_at = _parse_first_down_at(d.pop("firstDownAt", UNSET))

        def _parse_last_observed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_observed_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_observed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_observed_at = _parse_last_observed_at(d.pop("lastObservedAt", UNSET))

        _signals = d.pop("signals", UNSET)
        signals: BoxWatchSignals | Unset
        if isinstance(_signals, Unset):
            signals = UNSET
        else:
            signals = BoxWatchSignals.from_dict(_signals)

        def _parse_hold_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                hold_until_type_0 = datetime.datetime.fromisoformat(data)

                return hold_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        hold_until = _parse_hold_until(d.pop("holdUntil", UNSET))

        hold_reason = d.pop("holdReason", UNSET)

        box_watch = cls(
            worker_id=worker_id,
            hostname=hostname,
            health=health,
            consecutive_down=consecutive_down,
            first_down_at=first_down_at,
            last_observed_at=last_observed_at,
            signals=signals,
            hold_until=hold_until,
            hold_reason=hold_reason,
        )

        box_watch.additional_properties = d
        return box_watch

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
