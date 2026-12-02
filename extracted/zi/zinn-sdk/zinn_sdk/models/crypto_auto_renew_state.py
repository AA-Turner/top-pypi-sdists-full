from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.crypto_auto_renew_state_status import CryptoAutoRenewStateStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="CryptoAutoRenewState")


@_attrs_define
class CryptoAutoRenewState:
    """
    Attributes:
        available (bool): Whether customers can choose crypto auto-renew right now.
        enabled (bool):
        status (CryptoAutoRenewStateStatus): `scheduled` — chosen; the first link is e-mailed at the next renewal.
            `active` — NOWPayments is sending links each period.
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        email (str | Unset):
        amount_minor (int | None | Unset): The renewal amount each link asks for, tax included, in minor units.
        currency (None | str | Unset):
        interval_days (int | None | Unset):
        vendor_status (str | Unset): The processor's last status (WAITING_PAY, PAID, PARTIALLY_PAID, EXPIRED) or empty.
        last_paid_at (datetime.datetime | None | Unset):
    """

    available: bool
    enabled: bool
    status: CryptoAutoRenewStateStatus
    subscription_id: UUID
    email: str | Unset = UNSET
    amount_minor: int | None | Unset = UNSET
    currency: None | str | Unset = UNSET
    interval_days: int | None | Unset = UNSET
    vendor_status: str | Unset = UNSET
    last_paid_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        enabled = self.enabled

        status = self.status.value

        subscription_id = str(self.subscription_id)

        email = self.email

        amount_minor: int | None | Unset
        if isinstance(self.amount_minor, Unset):
            amount_minor = UNSET
        else:
            amount_minor = self.amount_minor

        currency: None | str | Unset
        if isinstance(self.currency, Unset):
            currency = UNSET
        else:
            currency = self.currency

        interval_days: int | None | Unset
        if isinstance(self.interval_days, Unset):
            interval_days = UNSET
        else:
            interval_days = self.interval_days

        vendor_status = self.vendor_status

        last_paid_at: None | str | Unset
        if isinstance(self.last_paid_at, Unset):
            last_paid_at = UNSET
        elif isinstance(self.last_paid_at, datetime.datetime):
            last_paid_at = self.last_paid_at.isoformat()
        else:
            last_paid_at = self.last_paid_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "enabled": enabled,
                "status": status,
                "subscription_id": subscription_id,
            }
        )
        if email is not UNSET:
            field_dict["email"] = email
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if interval_days is not UNSET:
            field_dict["interval_days"] = interval_days
        if vendor_status is not UNSET:
            field_dict["vendor_status"] = vendor_status
        if last_paid_at is not UNSET:
            field_dict["last_paid_at"] = last_paid_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        enabled = d.pop("enabled")

        status = CryptoAutoRenewStateStatus(d.pop("status"))

        subscription_id = UUID(d.pop("subscription_id"))

        email = d.pop("email", UNSET)

        def _parse_amount_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor", UNSET))

        def _parse_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        currency = _parse_currency(d.pop("currency", UNSET))

        def _parse_interval_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        interval_days = _parse_interval_days(d.pop("interval_days", UNSET))

        vendor_status = d.pop("vendor_status", UNSET)

        def _parse_last_paid_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_paid_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_paid_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_paid_at = _parse_last_paid_at(d.pop("last_paid_at", UNSET))

        crypto_auto_renew_state = cls(
            available=available,
            enabled=enabled,
            status=status,
            subscription_id=subscription_id,
            email=email,
            amount_minor=amount_minor,
            currency=currency,
            interval_days=interval_days,
            vendor_status=vendor_status,
            last_paid_at=last_paid_at,
        )

        crypto_auto_renew_state.additional_properties = d
        return crypto_auto_renew_state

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
