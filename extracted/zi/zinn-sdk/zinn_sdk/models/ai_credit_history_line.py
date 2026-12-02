from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_credit_history_line_kind import AiCreditHistoryLineKind

T = TypeVar("T", bound="AiCreditHistoryLine")


@_attrs_define
class AiCreditHistoryLine:
    """One movement on the customer's own balance, read straight from the credit ledger and **never joined to usage**. Some
    movements are not model calls — a pack purchase, a staff adjustment, an AI-visibility audit billed from a data
    vendor — so a list built from usage rows would show a balance dropping with nothing explaining it.

    `reference` and `actor` are deliberately absent: the first is an internal idempotency key, the second is operator
    vocabulary. `note` is the readable field.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            kind (AiCreditHistoryLineKind):
            delta_micros (int): Signed USD micros. Positive credits the organization, negative debits it.
            balance_after_micros (int):
            currency (str):  Example: USD.
            note (str):
            ts (datetime.datetime):
    """

    id: UUID
    kind: AiCreditHistoryLineKind
    delta_micros: int
    balance_after_micros: int
    currency: str
    note: str
    ts: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        delta_micros = self.delta_micros

        balance_after_micros = self.balance_after_micros

        currency = self.currency

        note = self.note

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
                "ts": ts,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = AiCreditHistoryLineKind(d.pop("kind"))

        delta_micros = d.pop("delta_micros")

        balance_after_micros = d.pop("balance_after_micros")

        currency = d.pop("currency")

        note = d.pop("note")

        ts = datetime.datetime.fromisoformat(d.pop("ts"))

        ai_credit_history_line = cls(
            id=id,
            kind=kind,
            delta_micros=delta_micros,
            balance_after_micros=balance_after_micros,
            currency=currency,
            note=note,
            ts=ts,
        )

        ai_credit_history_line.additional_properties = d
        return ai_credit_history_line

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
