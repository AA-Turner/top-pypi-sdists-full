from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.subscription_term_schedule_reason import SubscriptionTermScheduleReason

T = TypeVar("T", bound="SubscriptionTermSchedule")


@_attrs_define
class SubscriptionTermSchedule:
    """A yearly subscription's move back to monthly billing at the end of its paid year. Integer minor units (never a
    float).

        Attributes:
            available (bool): Whether the change can be scheduled now.
            reason (SubscriptionTermScheduleReason): Empty when available or scheduled; otherwise one stable code.
            currency (str): ISO 4217 currency of every figure.
            monthly_price_minor (int): The monthly price charged from `effective_at` (the snapshot once scheduled); 0 when
                not available.
            effective_at (datetime.datetime | None): The end of the paid year, when the first monthly period starts.
            scheduled (bool): A change to monthly is pending.
            cancellable (bool): The pending change can still be withdrawn.
            billed_by_paypal (bool): Billed through a PayPal agreement.
            left_paypal (bool): The PayPal agreement was closed ahead of the monthly renewal.
    """

    available: bool
    reason: SubscriptionTermScheduleReason
    currency: str
    monthly_price_minor: int
    effective_at: datetime.datetime | None
    scheduled: bool
    cancellable: bool
    billed_by_paypal: bool
    left_paypal: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        currency = self.currency

        monthly_price_minor = self.monthly_price_minor

        effective_at: None | str
        if isinstance(self.effective_at, datetime.datetime):
            effective_at = self.effective_at.isoformat()
        else:
            effective_at = self.effective_at

        scheduled = self.scheduled

        cancellable = self.cancellable

        billed_by_paypal = self.billed_by_paypal

        left_paypal = self.left_paypal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "currency": currency,
                "monthly_price_minor": monthly_price_minor,
                "effective_at": effective_at,
                "scheduled": scheduled,
                "cancellable": cancellable,
                "billed_by_paypal": billed_by_paypal,
                "left_paypal": left_paypal,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        reason = SubscriptionTermScheduleReason(d.pop("reason"))

        currency = d.pop("currency")

        monthly_price_minor = d.pop("monthly_price_minor")

        def _parse_effective_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                effective_at_type_0 = datetime.datetime.fromisoformat(data)

                return effective_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        effective_at = _parse_effective_at(d.pop("effective_at"))

        scheduled = d.pop("scheduled")

        cancellable = d.pop("cancellable")

        billed_by_paypal = d.pop("billed_by_paypal")

        left_paypal = d.pop("left_paypal")

        subscription_term_schedule = cls(
            available=available,
            reason=reason,
            currency=currency,
            monthly_price_minor=monthly_price_minor,
            effective_at=effective_at,
            scheduled=scheduled,
            cancellable=cancellable,
            billed_by_paypal=billed_by_paypal,
            left_paypal=left_paypal,
        )

        subscription_term_schedule.additional_properties = d
        return subscription_term_schedule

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
