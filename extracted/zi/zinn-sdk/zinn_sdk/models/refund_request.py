from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.refund_policy_class import RefundPolicyClass
from ..models.refund_request_status import RefundRequestStatus

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="RefundRequest")


@_attrs_define
class RefundRequest:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (RefundRequestStatus): A refund request's lifecycle state (docs/05 §4.13).
        policy_class (RefundPolicyClass): How the refund policy classified a request (captured at request time).
        amount (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        to_wallet (bool): Where the refund went. `true` (every refund): issued as Zinn® credit to the account wallet.
            `false` only when the owner's override sent it back to the original payment method (owner ruling 2026-10-26).
        reason (str):
        decided_by (str):
        decision_note (str):
        decided_at (datetime.datetime | None):
        refund_reference (str): Set once the refund has been issued (its idempotency key).
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
    """

    id: UUID
    org_id: UUID
    order_id: UUID
    status: RefundRequestStatus
    policy_class: RefundPolicyClass
    amount: MoneyAmount
    to_wallet: bool
    reason: str
    decided_by: str
    decision_note: str
    decided_at: datetime.datetime | None
    refund_reference: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        order_id = str(self.order_id)

        status = self.status.value

        policy_class = self.policy_class.value

        amount = self.amount.to_dict()

        to_wallet = self.to_wallet

        reason = self.reason

        decided_by = self.decided_by

        decision_note = self.decision_note

        decided_at: None | str
        if isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        refund_reference = self.refund_reference

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "order_id": order_id,
                "status": status,
                "policy_class": policy_class,
                "amount": amount,
                "to_wallet": to_wallet,
                "reason": reason,
                "decided_by": decided_by,
                "decision_note": decision_note,
                "decided_at": decided_at,
                "refund_reference": refund_reference,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        order_id = UUID(d.pop("order_id"))

        status = RefundRequestStatus(d.pop("status"))

        policy_class = RefundPolicyClass(d.pop("policy_class"))

        amount = MoneyAmount.from_dict(d.pop("amount"))

        to_wallet = d.pop("to_wallet")

        reason = d.pop("reason")

        decided_by = d.pop("decided_by")

        decision_note = d.pop("decision_note")

        def _parse_decided_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        decided_at = _parse_decided_at(d.pop("decided_at"))

        refund_reference = d.pop("refund_reference")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        refund_request = cls(
            id=id,
            org_id=org_id,
            order_id=order_id,
            status=status,
            policy_class=policy_class,
            amount=amount,
            to_wallet=to_wallet,
            reason=reason,
            decided_by=decided_by,
            decision_note=decision_note,
            decided_at=decided_at,
            refund_reference=refund_reference,
            created_at=created_at,
            updated_at=updated_at,
        )

        refund_request.additional_properties = d
        return refund_request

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
