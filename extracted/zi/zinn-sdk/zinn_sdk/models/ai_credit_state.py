from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AiCreditState")


@_attrs_define
class AiCreditState:
    """
    Attributes:
        balance_micros (int):
        plan_credit_micros (int): The part of `balance_micros` an AI Hosting plan included, in USD micros. It is
            spendable on AI Hosting only (inference, the AI site builder and editor, chat, AI environments); every other
            credit-priced feature spends the rest (bought top-up credit) and refuses `PLAN_CREDITS_AI_HOSTING_ONLY` when
            only plan credit is left (owner ruling 2026-11-03).
        currency (str):  Example: USD.
        is_low (bool): Whether the upsell may speak. Decided server-side so the banner, the header chip and the AI page
            cannot disagree about one customer.
        is_empty (bool): **Nothing can fund the next call** — no credit AND no included allowance left.

            ⛔ NOT "the balance is zero". The banner this drives says *"AI features have stopped until you top up"*, and
            until 2026-08-25 it said exactly that with the day's included allowance unspent and the engine still funding
            calls from it. A balance of `0` with allowance remaining is `is_empty: false`.
        included_remaining_micros (int): What is LEFT of today's included allowance, in USD micros. Sent down rather
            than re-derived by a client, for the same reason `is_low` is: a second implementation of "what is left" is a
            second answer, and the screen's is the one the customer believes.
        on_byo (bool): True only when a live customer key exists for EVERY provider we route to, so credits cannot be
            spent at all. The banner stays silent then. Not "this org has a key": one key still leaves the other providers
            billing credits.
        buys_via_wallet (bool): ONE wallet (owner ruling 2026-12-06): true for a direct account, which buys a pack as a
            wallet top-up (`POST /v1/wallet/top-ups` with `ai_pack`); false for a reseller (its pool is this ledger) and a
            reseller's client, which buy through `POST /v1/extras/{code}/purchase`.
        wallet_room_micros (int): ONE wallet: what the account's wallet can still pay for AI once the AI ledger and the
            included allowance are used up (the same room the meter funds calls from). A direct account's credit pack lands
            in the wallet, so `balance_micros` alone reads 0 right after a purchase. Always 0 for the platform org.
        social_credits_remaining (int): What a Zinn® Social writer can spend right now, in Social credits (1 credit =
            USD 0.01): the AI ledger (plan credits count on the Social surfaces) plus the included allowance plus
            `wallet_room_micros`, divided by 10,000. Decided here, never by a client.
        last_pack_micros (int):
        typical_calls_remaining (int): How many assistant questions the current balance is worth, from the measured cost
            of one real question. An illustration — a long article costs several times more.
    """

    balance_micros: int
    plan_credit_micros: int
    currency: str
    is_low: bool
    is_empty: bool
    included_remaining_micros: int
    on_byo: bool
    buys_via_wallet: bool
    wallet_room_micros: int
    social_credits_remaining: int
    last_pack_micros: int
    typical_calls_remaining: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        balance_micros = self.balance_micros

        plan_credit_micros = self.plan_credit_micros

        currency = self.currency

        is_low = self.is_low

        is_empty = self.is_empty

        included_remaining_micros = self.included_remaining_micros

        on_byo = self.on_byo

        buys_via_wallet = self.buys_via_wallet

        wallet_room_micros = self.wallet_room_micros

        social_credits_remaining = self.social_credits_remaining

        last_pack_micros = self.last_pack_micros

        typical_calls_remaining = self.typical_calls_remaining

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "balance_micros": balance_micros,
                "plan_credit_micros": plan_credit_micros,
                "currency": currency,
                "is_low": is_low,
                "is_empty": is_empty,
                "included_remaining_micros": included_remaining_micros,
                "on_byo": on_byo,
                "buys_via_wallet": buys_via_wallet,
                "wallet_room_micros": wallet_room_micros,
                "social_credits_remaining": social_credits_remaining,
                "last_pack_micros": last_pack_micros,
                "typical_calls_remaining": typical_calls_remaining,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        balance_micros = d.pop("balance_micros")

        plan_credit_micros = d.pop("plan_credit_micros")

        currency = d.pop("currency")

        is_low = d.pop("is_low")

        is_empty = d.pop("is_empty")

        included_remaining_micros = d.pop("included_remaining_micros")

        on_byo = d.pop("on_byo")

        buys_via_wallet = d.pop("buys_via_wallet")

        wallet_room_micros = d.pop("wallet_room_micros")

        social_credits_remaining = d.pop("social_credits_remaining")

        last_pack_micros = d.pop("last_pack_micros")

        typical_calls_remaining = d.pop("typical_calls_remaining")

        ai_credit_state = cls(
            balance_micros=balance_micros,
            plan_credit_micros=plan_credit_micros,
            currency=currency,
            is_low=is_low,
            is_empty=is_empty,
            included_remaining_micros=included_remaining_micros,
            on_byo=on_byo,
            buys_via_wallet=buys_via_wallet,
            wallet_room_micros=wallet_room_micros,
            social_credits_remaining=social_credits_remaining,
            last_pack_micros=last_pack_micros,
            typical_calls_remaining=typical_calls_remaining,
        )

        ai_credit_state.additional_properties = d
        return ai_credit_state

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
