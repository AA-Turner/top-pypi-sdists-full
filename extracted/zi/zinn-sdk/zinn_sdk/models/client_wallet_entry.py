from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.client_wallet_entry_kind import ClientWalletEntryKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="ClientWalletEntry")


@_attrs_define
class ClientWalletEntry:
    """One line of a client's statement of account. Append-only — a correction is a new line, never an edit, because
    editing one amount would silently falsify every running balance below it.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            kind (ClientWalletEntryKind): ⛔ `correction` is a STAFF correction of a credit grant, not a spend. It is its own
                kind because a customer reading `spend` is being told they bought something, and a correction is us taking back
                credit we granted by mistake. Adding a value here without its `wallet.kind.<value>` label renders the raw key to
                a customer on the money screen — `i18n/computedKeys.test.ts` derives that family from this enum and is what
                fails when one is missing. `refund` (2026-10-30) is a refund paid back as Zinn® credit — every refund is,
                including the automatic one for an order line that failed and provably bought nothing.
            amount_minor (int): Signed minor units — positive added to the float, negative took from it.
            currency (str):
            balance_after_minor (int): The running balance after this line, written by the server under the wallet's row
                lock. ⛔ Not a client-side sum: a total the browser computes disagrees with the server the first time a page
                boundary or a filter hides a row.
            reference (str): What the customer may read about the movement. On the Zinn® wallet it is derived, never a
                stored note: an order or invoice number the platform minted (a spend, a refund, a returned purchase), or empty
                for a staff adjustment or correction. Staff notes stay staff-only. On a reseller client wallet the CLIENT (`GET
                /v1/wallet`) reads only what the platform minted (a top-up, a spend, a reversal, `Refund of top-up <id>`) and an
                empty string on an `adjustment`; the reason the reseller typed on an adjustment or a card refund is the
                reseller's note and appears only on the reseller's own answers (the `/v1/reseller/client-wallets/...` adjustment
                and opening responses) and in the audit log.
            created_at (datetime.datetime):
            note (str | Unset): The line staff wrote FOR the customer on a grant or correction, shown under the movement on
                the Zinn® wallet statement. Empty when there is none and on reseller client wallets. Never the staff `reason`.
            order_id (None | Unset | UUID): The caller's own order that `reference` names, so the statement links to
                `/billing/orders/{order_id}`. Null for an invoice number, a line with no reference and on reseller client
                wallets.
    """

    id: UUID
    kind: ClientWalletEntryKind
    amount_minor: int
    currency: str
    balance_after_minor: int
    reference: str
    created_at: datetime.datetime
    note: str | Unset = UNSET
    order_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        amount_minor = self.amount_minor

        currency = self.currency

        balance_after_minor = self.balance_after_minor

        reference = self.reference

        created_at = self.created_at.isoformat()

        note = self.note

        order_id: None | str | Unset
        if isinstance(self.order_id, Unset):
            order_id = UNSET
        elif isinstance(self.order_id, UUID):
            order_id = str(self.order_id)
        else:
            order_id = self.order_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "amount_minor": amount_minor,
                "currency": currency,
                "balance_after_minor": balance_after_minor,
                "reference": reference,
                "created_at": created_at,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note
        if order_id is not UNSET:
            field_dict["order_id"] = order_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = ClientWalletEntryKind(d.pop("kind"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        balance_after_minor = d.pop("balance_after_minor")

        reference = d.pop("reference")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        note = d.pop("note", UNSET)

        def _parse_order_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                order_id_type_0 = UUID(data)

                return order_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        order_id = _parse_order_id(d.pop("order_id", UNSET))

        client_wallet_entry = cls(
            id=id,
            kind=kind,
            amount_minor=amount_minor,
            currency=currency,
            balance_after_minor=balance_after_minor,
            reference=reference,
            created_at=created_at,
            note=note,
            order_id=order_id,
        )

        client_wallet_entry.additional_properties = d
        return client_wallet_entry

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
