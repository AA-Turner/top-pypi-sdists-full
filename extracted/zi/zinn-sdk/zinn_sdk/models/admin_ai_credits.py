from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ai_credit_ledger_line import AiCreditLedgerLine


T = TypeVar("T", bound="AdminAiCredits")


@_attrs_define
class AdminAiCredits:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        balance_micros (int):
        currency (str):  Example: USD.
        entries (list[AiCreditLedgerLine]):
    """

    org_id: UUID
    balance_micros: int
    currency: str
    entries: list[AiCreditLedgerLine]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        balance_micros = self.balance_micros

        currency = self.currency

        entries = []
        for entries_item_data in self.entries:
            entries_item = entries_item_data.to_dict()
            entries.append(entries_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "balance_micros": balance_micros,
                "currency": currency,
                "entries": entries,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_credit_ledger_line import AiCreditLedgerLine  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        balance_micros = d.pop("balance_micros")

        currency = d.pop("currency")

        entries = []
        _entries = d.pop("entries")
        for entries_item_data in _entries:
            entries_item = AiCreditLedgerLine.from_dict(entries_item_data)

            entries.append(entries_item)

        admin_ai_credits = cls(
            org_id=org_id,
            balance_micros=balance_micros,
            currency=currency,
            entries=entries,
        )

        admin_ai_credits.additional_properties = d
        return admin_ai_credits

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
