from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_billing_schedule_trigger import TimeBillingScheduleTrigger
from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeBillingSchedule")


@_attrs_define
class TimeBillingSchedule:
    """
    Attributes:
        id (UUID):
        trigger (TimeBillingScheduleTrigger):
        currency (str):
        active (bool):
        client_id (None | Unset | UUID): `null` is the organisation-wide DEFAULT, covering every client without a row of
            its own. A per-client row replaces it rather than layering on it.
        day_of_month (int | None | Unset): ⛔ 1–28. The 29th to the 31st do not exist in every month, so a schedule set
            to the 31st would silently skip five of them a year.
        threshold_minor (int | None | Unset):
        next_run_at (datetime.datetime | None | Unset):
        last_attempted_at (datetime.datetime | None | Unset): Stamped for every schedule the sweep REACHES, before its
            result is read — so a client whose invoice fails still leaves the front of the queue.
        last_succeeded_at (datetime.datetime | None | Unset): A SECOND column, deliberately: one column cannot serve as
            both the cursor the sweep advances and the signal a staleness alarm reads.
        last_error (str | Unset):
    """

    id: UUID
    trigger: TimeBillingScheduleTrigger
    currency: str
    active: bool
    client_id: None | Unset | UUID = UNSET
    day_of_month: int | None | Unset = UNSET
    threshold_minor: int | None | Unset = UNSET
    next_run_at: datetime.datetime | None | Unset = UNSET
    last_attempted_at: datetime.datetime | None | Unset = UNSET
    last_succeeded_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        trigger = self.trigger.value

        currency = self.currency

        active = self.active

        client_id: None | str | Unset
        if isinstance(self.client_id, Unset):
            client_id = UNSET
        elif isinstance(self.client_id, UUID):
            client_id = str(self.client_id)
        else:
            client_id = self.client_id

        day_of_month: int | None | Unset
        if isinstance(self.day_of_month, Unset):
            day_of_month = UNSET
        else:
            day_of_month = self.day_of_month

        threshold_minor: int | None | Unset
        if isinstance(self.threshold_minor, Unset):
            threshold_minor = UNSET
        else:
            threshold_minor = self.threshold_minor

        next_run_at: None | str | Unset
        if isinstance(self.next_run_at, Unset):
            next_run_at = UNSET
        elif isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        last_attempted_at: None | str | Unset
        if isinstance(self.last_attempted_at, Unset):
            last_attempted_at = UNSET
        elif isinstance(self.last_attempted_at, datetime.datetime):
            last_attempted_at = self.last_attempted_at.isoformat()
        else:
            last_attempted_at = self.last_attempted_at

        last_succeeded_at: None | str | Unset
        if isinstance(self.last_succeeded_at, Unset):
            last_succeeded_at = UNSET
        elif isinstance(self.last_succeeded_at, datetime.datetime):
            last_succeeded_at = self.last_succeeded_at.isoformat()
        else:
            last_succeeded_at = self.last_succeeded_at

        last_error = self.last_error

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "trigger": trigger,
                "currency": currency,
                "active": active,
            }
        )
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if day_of_month is not UNSET:
            field_dict["day_of_month"] = day_of_month
        if threshold_minor is not UNSET:
            field_dict["threshold_minor"] = threshold_minor
        if next_run_at is not UNSET:
            field_dict["next_run_at"] = next_run_at
        if last_attempted_at is not UNSET:
            field_dict["last_attempted_at"] = last_attempted_at
        if last_succeeded_at is not UNSET:
            field_dict["last_succeeded_at"] = last_succeeded_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        trigger = TimeBillingScheduleTrigger(d.pop("trigger"))

        currency = d.pop("currency")

        active = d.pop("active")

        def _parse_client_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                client_id_type_0 = UUID(data)

                return client_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        client_id = _parse_client_id(d.pop("client_id", UNSET))

        def _parse_day_of_month(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        day_of_month = _parse_day_of_month(d.pop("day_of_month", UNSET))

        def _parse_threshold_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        threshold_minor = _parse_threshold_minor(d.pop("threshold_minor", UNSET))

        def _parse_next_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at", UNSET))

        def _parse_last_attempted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_attempted_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_attempted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_attempted_at = _parse_last_attempted_at(d.pop("last_attempted_at", UNSET))

        def _parse_last_succeeded_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_succeeded_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_succeeded_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_succeeded_at = _parse_last_succeeded_at(d.pop("last_succeeded_at", UNSET))

        last_error = d.pop("last_error", UNSET)

        time_billing_schedule = cls(
            id=id,
            trigger=trigger,
            currency=currency,
            active=active,
            client_id=client_id,
            day_of_month=day_of_month,
            threshold_minor=threshold_minor,
            next_run_at=next_run_at,
            last_attempted_at=last_attempted_at,
            last_succeeded_at=last_succeeded_at,
            last_error=last_error,
        )

        return time_billing_schedule
