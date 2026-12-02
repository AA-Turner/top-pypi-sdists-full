from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_orphan_debit_ledger import AdminOrphanDebitLedger

T = TypeVar("T", bound="AdminOrphanDebit")


@_attrs_define
class AdminOrphanDebit:
    """One wallet debit keyed to an order with no payment recorded at its attempt key (DAY-0351).

    Attributes:
        debit_id (UUID):
        ledger (AdminOrphanDebitLedger):
        org_id (UUID):
        order_id (UUID):
        order_ref (str):
        order_status (str):
        amount_minor (int): The debit in integer minor units (§2.8).
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        order_total_minor (int):
        order_currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
    """

    debit_id: UUID
    ledger: AdminOrphanDebitLedger
    org_id: UUID
    order_id: UUID
    order_ref: str
    order_status: str
    amount_minor: int
    currency: str
    order_total_minor: int
    order_currency: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        debit_id = str(self.debit_id)

        ledger = self.ledger.value

        org_id = str(self.org_id)

        order_id = str(self.order_id)

        order_ref = self.order_ref

        order_status = self.order_status

        amount_minor = self.amount_minor

        currency = self.currency

        order_total_minor = self.order_total_minor

        order_currency = self.order_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "debit_id": debit_id,
                "ledger": ledger,
                "org_id": org_id,
                "order_id": order_id,
                "order_ref": order_ref,
                "order_status": order_status,
                "amount_minor": amount_minor,
                "currency": currency,
                "order_total_minor": order_total_minor,
                "order_currency": order_currency,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        debit_id = UUID(d.pop("debit_id"))

        ledger = AdminOrphanDebitLedger(d.pop("ledger"))

        org_id = UUID(d.pop("org_id"))

        order_id = UUID(d.pop("order_id"))

        order_ref = d.pop("order_ref")

        order_status = d.pop("order_status")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        order_total_minor = d.pop("order_total_minor")

        order_currency = d.pop("order_currency")

        admin_orphan_debit = cls(
            debit_id=debit_id,
            ledger=ledger,
            org_id=org_id,
            order_id=order_id,
            order_ref=order_ref,
            order_status=order_status,
            amount_minor=amount_minor,
            currency=currency,
            order_total_minor=order_total_minor,
            order_currency=order_currency,
        )

        admin_orphan_debit.additional_properties = d
        return admin_orphan_debit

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
