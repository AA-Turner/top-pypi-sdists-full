from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_orphan_debit_resolution_action import AdminOrphanDebitResolutionAction
from ..models.admin_orphan_debit_resolution_ledger import AdminOrphanDebitResolutionLedger

T = TypeVar("T", bound="AdminOrphanDebitResolution")


@_attrs_define
class AdminOrphanDebitResolution:
    """The ONE staff decision on an orphan wallet debit.

    Attributes:
        id (UUID):
        debit_id (str):
        org_id (UUID):
        order_id (UUID):
        ledger (AdminOrphanDebitResolutionLedger):
        action (AdminOrphanDebitResolutionAction):
        amount_minor (int):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        result_ref (str): `apply`: the Payment id; `give_back`: the credit's idempotency key; empty when
            `already_given_back` (no money moved).
        already_given_back (bool): True when staff recorded the debit as already given back by an earlier credit: no
            money moved.
        found_credit_ref (str): When `already_given_back`: the later credit found (`<ledger>:<id>`); else empty.
        actor (str):
        reason (str):
        created_at (datetime.datetime):
        created (bool): False on a second press (nothing was done).
    """

    id: UUID
    debit_id: str
    org_id: UUID
    order_id: UUID
    ledger: AdminOrphanDebitResolutionLedger
    action: AdminOrphanDebitResolutionAction
    amount_minor: int
    currency: str
    result_ref: str
    already_given_back: bool
    found_credit_ref: str
    actor: str
    reason: str
    created_at: datetime.datetime
    created: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        debit_id = self.debit_id

        org_id = str(self.org_id)

        order_id = str(self.order_id)

        ledger = self.ledger.value

        action = self.action.value

        amount_minor = self.amount_minor

        currency = self.currency

        result_ref = self.result_ref

        already_given_back = self.already_given_back

        found_credit_ref = self.found_credit_ref

        actor = self.actor

        reason = self.reason

        created_at = self.created_at.isoformat()

        created = self.created

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "debit_id": debit_id,
                "org_id": org_id,
                "order_id": order_id,
                "ledger": ledger,
                "action": action,
                "amount_minor": amount_minor,
                "currency": currency,
                "result_ref": result_ref,
                "already_given_back": already_given_back,
                "found_credit_ref": found_credit_ref,
                "actor": actor,
                "reason": reason,
                "created_at": created_at,
                "created": created,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        debit_id = d.pop("debit_id")

        org_id = UUID(d.pop("org_id"))

        order_id = UUID(d.pop("order_id"))

        ledger = AdminOrphanDebitResolutionLedger(d.pop("ledger"))

        action = AdminOrphanDebitResolutionAction(d.pop("action"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        result_ref = d.pop("result_ref")

        already_given_back = d.pop("already_given_back")

        found_credit_ref = d.pop("found_credit_ref")

        actor = d.pop("actor")

        reason = d.pop("reason")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        created = d.pop("created")

        admin_orphan_debit_resolution = cls(
            id=id,
            debit_id=debit_id,
            org_id=org_id,
            order_id=order_id,
            ledger=ledger,
            action=action,
            amount_minor=amount_minor,
            currency=currency,
            result_ref=result_ref,
            already_given_back=already_given_back,
            found_credit_ref=found_credit_ref,
            actor=actor,
            reason=reason,
            created_at=created_at,
            created=created,
        )

        admin_orphan_debit_resolution.additional_properties = d
        return admin_orphan_debit_resolution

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
