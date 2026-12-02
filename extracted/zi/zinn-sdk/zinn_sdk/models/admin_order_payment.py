from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.payment_decline_class import PaymentDeclineClass
from ..models.payment_decline_class_type_1 import PaymentDeclineClassType1
from ..models.payment_status import PaymentStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminOrderPayment")


@_attrs_define
class AdminOrderPayment:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (PaymentStatus):
        amount_minor (int):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        provider (str): The payments driver that took the attempt.
        wallet_applied_minor (int | Unset): Wallet credit applied before the gateway was charged.
        refunded_minor (int | Unset):
        failure_reason (str | Unset):
        decline_class (PaymentDeclineClass | PaymentDeclineClassType1 | Unset): The class of this attempt's failure
            (PAYNOTICE, row 1108#29), decided from the gateway's machine codes when it failed. Empty when the attempt did
            not fail or was recorded before the class existed.
        created_at (datetime.datetime | Unset):
        refused_by (str | Unset): Staff only (P1-024): WHO refused a failed attempt. `bank:<code>` (the card's bank or
            PayPal's funding source), `payer:<code>` (crypto), `our_rule:postcode` / `our_rule` (one of OUR risk rules
            stopped it before the bank saw it), `our_error` (our request, account or the gateway) or `unknown`. Empty when
            it did not fail or predates the field. Never on the customer's `Payment`.
    """

    id: UUID
    status: PaymentStatus
    amount_minor: int
    currency: str
    provider: str
    wallet_applied_minor: int | Unset = UNSET
    refunded_minor: int | Unset = UNSET
    failure_reason: str | Unset = UNSET
    decline_class: PaymentDeclineClass | PaymentDeclineClassType1 | Unset = UNSET
    created_at: datetime.datetime | Unset = UNSET
    refused_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        amount_minor = self.amount_minor

        currency = self.currency

        provider = self.provider

        wallet_applied_minor = self.wallet_applied_minor

        refunded_minor = self.refunded_minor

        failure_reason = self.failure_reason

        decline_class: str | Unset
        if isinstance(self.decline_class, Unset):
            decline_class = UNSET
        elif isinstance(self.decline_class, PaymentDeclineClass):
            decline_class = self.decline_class.value
        else:
            decline_class = self.decline_class.value

        created_at: str | Unset = UNSET
        if not isinstance(self.created_at, Unset):
            created_at = self.created_at.isoformat()

        refused_by = self.refused_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
                "provider": provider,
            }
        )
        if wallet_applied_minor is not UNSET:
            field_dict["wallet_applied_minor"] = wallet_applied_minor
        if refunded_minor is not UNSET:
            field_dict["refunded_minor"] = refunded_minor
        if failure_reason is not UNSET:
            field_dict["failure_reason"] = failure_reason
        if decline_class is not UNSET:
            field_dict["decline_class"] = decline_class
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if refused_by is not UNSET:
            field_dict["refused_by"] = refused_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = PaymentStatus(d.pop("status"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        provider = d.pop("provider")

        wallet_applied_minor = d.pop("wallet_applied_minor", UNSET)

        refunded_minor = d.pop("refunded_minor", UNSET)

        failure_reason = d.pop("failure_reason", UNSET)

        def _parse_decline_class(data: object) -> PaymentDeclineClass | PaymentDeclineClassType1 | Unset:
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decline_class_type_0 = PaymentDeclineClass(data)

                return decline_class_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, str):
                raise TypeError()
            decline_class_type_1 = PaymentDeclineClassType1(data)

            return decline_class_type_1

        decline_class = _parse_decline_class(d.pop("decline_class", UNSET))

        _created_at = d.pop("created_at", UNSET)
        created_at: datetime.datetime | Unset
        if isinstance(_created_at, Unset):
            created_at = UNSET
        else:
            created_at = datetime.datetime.fromisoformat(_created_at)

        refused_by = d.pop("refused_by", UNSET)

        admin_order_payment = cls(
            id=id,
            status=status,
            amount_minor=amount_minor,
            currency=currency,
            provider=provider,
            wallet_applied_minor=wallet_applied_minor,
            refunded_minor=refunded_minor,
            failure_reason=failure_reason,
            decline_class=decline_class,
            created_at=created_at,
            refused_by=refused_by,
        )

        admin_order_payment.additional_properties = d
        return admin_order_payment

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
