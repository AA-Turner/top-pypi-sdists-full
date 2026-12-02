from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="IdeAssistCredit")


@_attrs_define
class IdeAssistCredit:
    """What the web editor shows beside its assistant: what is left to spend, and where the customer adds more. Read from
    the one AI meter every other surface uses — there is no second balance for the editor.

        Attributes:
            available (bool): False when the meter could not be read. A third state on purpose: *we could not look* is not
                *you have nothing*, and collapsing them puts a top-up prompt in front of an account that is perfectly funded.
                Every other field is absent when this is false.
            currency (str | Unset): ISO 4217, for the amounts below.
            balance_micros (int | Unset): Purchased credit held, in USD micros. ⛔ Not what they can spend — see
                `spendable_micros`.
            spendable_micros (int | Unset): Everything that can pay for the next call: the balance PLUS what is left of
                today's included allowance. **This is the number the editor renders.**
            included_remaining_micros (int | Unset): What is left of today's included allowance, in USD micros.
            is_low (bool | Unset): Whether what is spendable is low enough to say so. Computed by the meter rather than by
                each screen, because a second implementation of "low" is a second answer and the screen's is the one the
                customer believes.
            is_empty (bool | Unset): Nothing can fund the next call — no credit and no allowance left.
            on_byo (bool | Unset): The organisation holds a live key for every provider we route to, so credit genuinely
                cannot be spent. The editor shows no top-up affordance here: selling credit to somebody whose every call runs on
                their own key sells them nothing.
            top_up_url (str | Unset): Where this customer adds credit, resolved from **their own brand** — a reseller's
                customer is never sent to a hostname that is not their reseller's. Empty when `on_byo` is true, or when no brand
                could be resolved; the editor then renders the balance without a link rather than inventing one.
    """

    available: bool
    currency: str | Unset = UNSET
    balance_micros: int | Unset = UNSET
    spendable_micros: int | Unset = UNSET
    included_remaining_micros: int | Unset = UNSET
    is_low: bool | Unset = UNSET
    is_empty: bool | Unset = UNSET
    on_byo: bool | Unset = UNSET
    top_up_url: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        currency = self.currency

        balance_micros = self.balance_micros

        spendable_micros = self.spendable_micros

        included_remaining_micros = self.included_remaining_micros

        is_low = self.is_low

        is_empty = self.is_empty

        on_byo = self.on_byo

        top_up_url = self.top_up_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if balance_micros is not UNSET:
            field_dict["balance_micros"] = balance_micros
        if spendable_micros is not UNSET:
            field_dict["spendable_micros"] = spendable_micros
        if included_remaining_micros is not UNSET:
            field_dict["included_remaining_micros"] = included_remaining_micros
        if is_low is not UNSET:
            field_dict["is_low"] = is_low
        if is_empty is not UNSET:
            field_dict["is_empty"] = is_empty
        if on_byo is not UNSET:
            field_dict["on_byo"] = on_byo
        if top_up_url is not UNSET:
            field_dict["top_up_url"] = top_up_url

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        currency = d.pop("currency", UNSET)

        balance_micros = d.pop("balance_micros", UNSET)

        spendable_micros = d.pop("spendable_micros", UNSET)

        included_remaining_micros = d.pop("included_remaining_micros", UNSET)

        is_low = d.pop("is_low", UNSET)

        is_empty = d.pop("is_empty", UNSET)

        on_byo = d.pop("on_byo", UNSET)

        top_up_url = d.pop("top_up_url", UNSET)

        ide_assist_credit = cls(
            available=available,
            currency=currency,
            balance_micros=balance_micros,
            spendable_micros=spendable_micros,
            included_remaining_micros=included_remaining_micros,
            is_low=is_low,
            is_empty=is_empty,
            on_byo=on_byo,
            top_up_url=top_up_url,
        )

        ide_assist_credit.additional_properties = d
        return ide_assist_credit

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
