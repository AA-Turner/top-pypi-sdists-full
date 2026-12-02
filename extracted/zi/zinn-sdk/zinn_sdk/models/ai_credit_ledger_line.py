from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_credit_ledger_line_kind import AiCreditLedgerLineKind

T = TypeVar("T", bound="AiCreditLedgerLine")


@_attrs_define
class AiCreditLedgerLine:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (AiCreditLedgerLineKind):
        delta_micros (int): Signed. Positive credits the organization, negative debits it.
        balance_after_micros (int): A display convenience computed under the same row lock as the insert. **Never the
            source of truth** — the balance is a `SUM`, so one lost or out-of-order write cannot silently redefine what a
            customer holds.
        currency (str):  Example: USD.
        note (str):
        actor (str):
        ts (datetime.datetime):
    """

    id: UUID
    kind: AiCreditLedgerLineKind
    delta_micros: int
    balance_after_micros: int
    currency: str
    note: str
    actor: str
    ts: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        delta_micros = self.delta_micros

        balance_after_micros = self.balance_after_micros

        currency = self.currency

        note = self.note

        actor = self.actor

        ts = self.ts.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "delta_micros": delta_micros,
                "balance_after_micros": balance_after_micros,
                "currency": currency,
                "note": note,
                "actor": actor,
                "ts": ts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = AiCreditLedgerLineKind(d.pop("kind"))

        delta_micros = d.pop("delta_micros")

        balance_after_micros = d.pop("balance_after_micros")

        currency = d.pop("currency")

        note = d.pop("note")

        actor = d.pop("actor")

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        ai_credit_ledger_line = cls(
            id=id,
            kind=kind,
            delta_micros=delta_micros,
            balance_after_micros=balance_after_micros,
            currency=currency,
            note=note,
            actor=actor,
            ts=ts,
        )

        ai_credit_ledger_line.additional_properties = d
        return ai_credit_ledger_line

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
