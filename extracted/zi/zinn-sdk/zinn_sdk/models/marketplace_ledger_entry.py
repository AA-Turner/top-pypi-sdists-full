from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_ledger_entry_entry_type import MarketplaceLedgerEntryEntryType
from ..models.marketplace_ledger_entry_state import MarketplaceLedgerEntryState
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceLedgerEntry")


@_attrs_define
class MarketplaceLedgerEntry:
    """One append-only line of the engine-side ledger (docs/82 §1, §7). There is no escrow party: Zinn® is merchant of
    record, buys from the vendor NET and self-bills, so a payable is an unpaid SUPPLIER balance and not money held on
    someone's behalf.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            entry_type (MarketplaceLedgerEntryEntryType):
            state (MarketplaceLedgerEntryState): `pending` IS the buyer-protection promise, expressed as a row state — a
                payable the buyer has not accepted is invisible to every payout run.
            amount_minor (int): Signed. Positive is owed TO the party, negative is paid away from them, so summing a party's
                rows is their balance with no per-type sign table to get wrong.
            currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
            created_at (datetime.datetime):
            note (str | Unset):
            sale_id (None | Unset | UUID):
            released_at (datetime.datetime | None | Unset):
            settled_at (datetime.datetime | None | Unset):
    """

    id: UUID
    entry_type: MarketplaceLedgerEntryEntryType
    state: MarketplaceLedgerEntryState
    amount_minor: int
    currency: str
    created_at: datetime.datetime
    note: str | Unset = UNSET
    sale_id: None | Unset | UUID = UNSET
    released_at: datetime.datetime | None | Unset = UNSET
    settled_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        entry_type = self.entry_type.value

        state = self.state.value

        amount_minor = self.amount_minor

        currency = self.currency

        created_at = self.created_at.isoformat()

        note = self.note

        sale_id: None | str | Unset
        if isinstance(self.sale_id, Unset):
            sale_id = UNSET
        elif isinstance(self.sale_id, UUID):
            sale_id = str(self.sale_id)
        else:
            sale_id = self.sale_id

        released_at: None | str | Unset
        if isinstance(self.released_at, Unset):
            released_at = UNSET
        elif isinstance(self.released_at, datetime.datetime):
            released_at = self.released_at.isoformat()
        else:
            released_at = self.released_at

        settled_at: None | str | Unset
        if isinstance(self.settled_at, Unset):
            settled_at = UNSET
        elif isinstance(self.settled_at, datetime.datetime):
            settled_at = self.settled_at.isoformat()
        else:
            settled_at = self.settled_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "entry_type": entry_type,
                "state": state,
                "amount_minor": amount_minor,
                "currency": currency,
                "created_at": created_at,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note
        if sale_id is not UNSET:
            field_dict["sale_id"] = sale_id
        if released_at is not UNSET:
            field_dict["released_at"] = released_at
        if settled_at is not UNSET:
            field_dict["settled_at"] = settled_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        entry_type = MarketplaceLedgerEntryEntryType(d.pop("entry_type"))

        state = MarketplaceLedgerEntryState(d.pop("state"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        note = d.pop("note", UNSET)

        def _parse_sale_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                sale_id_type_0 = UUID(data)

                return sale_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        sale_id = _parse_sale_id(d.pop("sale_id", UNSET))

        def _parse_released_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                released_at_type_0 = datetime.datetime.fromisoformat(data)

                return released_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        released_at = _parse_released_at(d.pop("released_at", UNSET))

        def _parse_settled_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                settled_at_type_0 = datetime.datetime.fromisoformat(data)

                return settled_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        settled_at = _parse_settled_at(d.pop("settled_at", UNSET))

        marketplace_ledger_entry = cls(
            id=id,
            entry_type=entry_type,
            state=state,
            amount_minor=amount_minor,
            currency=currency,
            created_at=created_at,
            note=note,
            sale_id=sale_id,
            released_at=released_at,
            settled_at=settled_at,
        )

        marketplace_ledger_entry.additional_properties = d
        return marketplace_ledger_entry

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
