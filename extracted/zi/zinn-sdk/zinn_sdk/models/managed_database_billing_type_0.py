from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ManagedDatabaseBillingType0")


@_attrs_define
class ManagedDatabaseBillingType0:
    """The subscription paying for this database — what it costs, and when it next renews.

    ⛔ `null` means **no subscription pays for it**, which is a real state (a row created before databases were buyable,
    or by staff tooling) and is shown as such rather than rendered as a price of zero.

        Attributes:
            subscription_id (UUID):
            status (str): `active`, `past_due`, `canceled`, …
            amount_minor (int): The recurring charge in integer minor units (§2.8 — money is never a float).
            currency (str):  Example: USD.
            interval (str): The cadence it recurs on. Managed databases are sold monthly.
            current_period_end (datetime.datetime | None | Unset): When the current period ends, i.e. when it next renews.
    """

    subscription_id: UUID
    status: str
    amount_minor: int
    currency: str
    interval: str
    current_period_end: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription_id = str(self.subscription_id)

        status = self.status

        amount_minor = self.amount_minor

        currency = self.currency

        interval = self.interval

        current_period_end: None | str | Unset
        if isinstance(self.current_period_end, Unset):
            current_period_end = UNSET
        elif isinstance(self.current_period_end, datetime.datetime):
            current_period_end = self.current_period_end.isoformat()
        else:
            current_period_end = self.current_period_end

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
                "interval": interval,
            }
        )
        if current_period_end is not UNSET:
            field_dict["current_period_end"] = current_period_end

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        status = d.pop("status")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        def _parse_current_period_end(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                current_period_end_type_0 = datetime.datetime.fromisoformat(data)

                return current_period_end_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        current_period_end = _parse_current_period_end(d.pop("current_period_end", UNSET))

        managed_database_billing_type_0 = cls(
            subscription_id=subscription_id,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
            interval=interval,
            current_period_end=current_period_end,
        )

        managed_database_billing_type_0.additional_properties = d
        return managed_database_billing_type_0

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
