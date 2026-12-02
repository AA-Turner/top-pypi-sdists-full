from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.time_billing_schedule_write_trigger import TimeBillingScheduleWriteTrigger
from ..types import UNSET, Unset

T = TypeVar("T", bound="TimeBillingScheduleWrite")


@_attrs_define
class TimeBillingScheduleWrite:
    """
    Attributes:
        trigger (TimeBillingScheduleWriteTrigger):
        client_id (None | Unset | UUID):
        day_of_month (int | None | Unset):
        threshold_minor (int | None | Unset):
        currency (str | Unset):  Default: 'GBP'.
        active (bool | Unset):  Default: True.
        org_id (UUID | Unset):
    """

    trigger: TimeBillingScheduleWriteTrigger
    client_id: None | Unset | UUID = UNSET
    day_of_month: int | None | Unset = UNSET
    threshold_minor: int | None | Unset = UNSET
    currency: str | Unset = "GBP"
    active: bool | Unset = True
    org_id: UUID | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        trigger = self.trigger.value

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

        currency = self.currency

        active = self.active

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "trigger": trigger,
            }
        )
        if client_id is not UNSET:
            field_dict["client_id"] = client_id
        if day_of_month is not UNSET:
            field_dict["day_of_month"] = day_of_month
        if threshold_minor is not UNSET:
            field_dict["threshold_minor"] = threshold_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if active is not UNSET:
            field_dict["active"] = active
        if org_id is not UNSET:
            field_dict["org_id"] = org_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        trigger = TimeBillingScheduleWriteTrigger(d.pop("trigger"))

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

        currency = d.pop("currency", UNSET)

        active = d.pop("active", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        time_billing_schedule_write = cls(
            trigger=trigger,
            client_id=client_id,
            day_of_month=day_of_month,
            threshold_minor=threshold_minor,
            currency=currency,
            active=active,
            org_id=org_id,
        )

        return time_billing_schedule_write
