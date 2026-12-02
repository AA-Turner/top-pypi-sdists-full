from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.crypto_auto_renew_admin_row_status import CryptoAutoRenewAdminRowStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="CryptoAutoRenewAdminRow")


@_attrs_define
class CryptoAutoRenewAdminRow:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (CryptoAutoRenewAdminRowStatus):
        email (str):
        enabled (bool | Unset):
        amount_minor (int | None | Unset):
        currency (None | str | Unset):
        interval_days (int | None | Unset):
        vendor_status (str | Unset):
        vendor_plan_id (str | Unset):
        vendor_subscription_id (str | Unset):
        last_paid_at (datetime.datetime | None | Unset):
        last_error (str | Unset):
        created_at (datetime.datetime | Unset):
        cancelled_at (datetime.datetime | None | Unset):
    """

    id: UUID
    org_id: UUID
    subscription_id: UUID
    status: CryptoAutoRenewAdminRowStatus
    email: str
    enabled: bool | Unset = UNSET
    amount_minor: int | None | Unset = UNSET
    currency: None | str | Unset = UNSET
    interval_days: int | None | Unset = UNSET
    vendor_status: str | Unset = UNSET
    vendor_plan_id: str | Unset = UNSET
    vendor_subscription_id: str | Unset = UNSET
    last_paid_at: datetime.datetime | None | Unset = UNSET
    last_error: str | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    cancelled_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        subscription_id = str(self.subscription_id)

        status = self.status.value

        email = self.email

        enabled = self.enabled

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

        vendor_plan_id = self.vendor_plan_id

        vendor_subscription_id = self.vendor_subscription_id

        last_paid_at: None | str | Unset
        if isinstance(self.last_paid_at, Unset):
            last_paid_at = UNSET
        elif isinstance(self.last_paid_at, datetime.datetime):
            last_paid_at = self.last_paid_at.isoformat()
        else:
            last_paid_at = self.last_paid_at

        last_error = self.last_error

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        cancelled_at: None | str | Unset
        if isinstance(self.cancelled_at, Unset):
            cancelled_at = UNSET
        elif isinstance(self.cancelled_at, datetime.datetime):
            cancelled_at = self.cancelled_at.isoformat()
        else:
            cancelled_at = self.cancelled_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "subscription_id": subscription_id,
                "status": status,
                "email": email,
            }
        )
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if interval_days is not UNSET:
            field_dict["interval_days"] = interval_days
        if vendor_status is not UNSET:
            field_dict["vendor_status"] = vendor_status
        if vendor_plan_id is not UNSET:
            field_dict["vendor_plan_id"] = vendor_plan_id
        if vendor_subscription_id is not UNSET:
            field_dict["vendor_subscription_id"] = vendor_subscription_id
        if last_paid_at is not UNSET:
            field_dict["last_paid_at"] = last_paid_at
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if cancelled_at is not UNSET:
            field_dict["cancelled_at"] = cancelled_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        subscription_id = UUID(d.pop("subscription_id"))

        status = CryptoAutoRenewAdminRowStatus(d.pop("status"))

        email = d.pop("email")

        enabled = d.pop("enabled", UNSET)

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

        vendor_plan_id = d.pop("vendor_plan_id", UNSET)

        vendor_subscription_id = d.pop("vendor_subscription_id", UNSET)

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

        last_error = d.pop("last_error", UNSET)

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        def _parse_cancelled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cancelled_at_type_0 = datetime.datetime.fromisoformat(data)

                return cancelled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        cancelled_at = _parse_cancelled_at(d.pop("cancelled_at", UNSET))

        crypto_auto_renew_admin_row = cls(
            id=id,
            org_id=org_id,
            subscription_id=subscription_id,
            status=status,
            email=email,
            enabled=enabled,
            amount_minor=amount_minor,
            currency=currency,
            interval_days=interval_days,
            vendor_status=vendor_status,
            vendor_plan_id=vendor_plan_id,
            vendor_subscription_id=vendor_subscription_id,
            last_paid_at=last_paid_at,
            last_error=last_error,
            created_at=created_at,
            cancelled_at=cancelled_at,
        )

        crypto_auto_renew_admin_row.additional_properties = d
        return crypto_auto_renew_admin_row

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
