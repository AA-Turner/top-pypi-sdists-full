from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="CryptoAutoRenewAdminPayment")


@_attrs_define
class CryptoAutoRenewAdminPayment:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        auto_renew_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        vendor_payment_id (str):
        amount_minor (int):
        currency (str):
        applied_order_id (None | str | Unset): The renewal order this payment settled; null while it is held as credit.
        received_at (datetime.datetime | Unset):
    """

    id: UUID
    org_id: UUID
    auto_renew_id: UUID
    vendor_payment_id: str
    amount_minor: int
    currency: str
    applied_order_id: None | str | Unset = UNSET
    received_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        auto_renew_id = str(self.auto_renew_id)

        vendor_payment_id = self.vendor_payment_id

        amount_minor = self.amount_minor

        currency = self.currency

        applied_order_id: None | str | Unset
        if isinstance(self.applied_order_id, Unset):
            applied_order_id = UNSET
        else:
            applied_order_id = self.applied_order_id

        received_at: str | Unset = UNSET
        if not isinstance(self.received_at, Unset):
            received_at = self.received_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "auto_renew_id": auto_renew_id,
                "vendor_payment_id": vendor_payment_id,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if applied_order_id is not UNSET:
            field_dict["applied_order_id"] = applied_order_id
        if received_at is not UNSET:
            field_dict["received_at"] = received_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        auto_renew_id = UUID(d.pop("auto_renew_id"))

        vendor_payment_id = d.pop("vendor_payment_id")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        def _parse_applied_order_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        applied_order_id = _parse_applied_order_id(d.pop("applied_order_id", UNSET))

        _received_at = d.pop("received_at", UNSET)
        received_at: datetime.datetime | Unset
        if isinstance(_received_at, Unset):
            received_at = UNSET
        else:
            received_at = datetime.datetime.fromisoformat(_received_at)

        crypto_auto_renew_admin_payment = cls(
            id=id,
            org_id=org_id,
            auto_renew_id=auto_renew_id,
            vendor_payment_id=vendor_payment_id,
            amount_minor=amount_minor,
            currency=currency,
            applied_order_id=applied_order_id,
            received_at=received_at,
        )

        crypto_auto_renew_admin_payment.additional_properties = d
        return crypto_auto_renew_admin_payment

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
