from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ai_credit_spend_pricing import AiCreditSpendPricing

T = TypeVar("T", bound="AiCreditSpend")


@_attrs_define
class AiCreditSpend:
    """One thing Zinn® AI credit pays for.

    Owner, 2026-08-24: *"is it clear what the ai credits can be used for? as surely its not only asking ai a question, i
    thought credits where for other things too?"* It was not. `code` is a stable key and never a label — for a metered
    spend it is the same value as `AiUsageLine.surface`, so a line on the enumeration matches a row on the customer's
    own 30-day breakdown. The words are translated by the client.

        Attributes:
            code (str):  Example: assistant.
            typical_charge_micros (int): What one typical job on this surface is charged, in USD micros (1,000,000 = one
                dollar), so the credits page can say what a job costs rather than only "By use". Measured, never typed: the cost
                of one real request of ordinary size times the margin. `0` means none is stated (a `fixed`, `free` or platform-
                only spend, or a spend priced from a vendor bill) — read `pricing`, never treat `0` as free.
            pricing (AiCreditSpendPricing): `metered` — you pay for what the model actually used, so the same job costs a
                different amount each time. `fixed` — a published price, charged once. `free` — it costs the customer nothing;
                the platform pays the provider and no balance moves. The three must not be presented alike: "about 220
                questions" is a useful illustration for the first and a nonsense for the other two.

                ⛔ `free` is a value of its own rather than `metered` with `price_minor: 0`, because a client cannot tell those
                apart: `metered` already carries `0` and means *"the price varies"*. Rendered as `metered`, Ask Zinn® appeared
                on the customer's credits page as **"By use"** — i.e. *your credit pays for this* — when it is free and has
                never charged anybody (owner ruling 2026-08-25).
            price_minor (int): Integer minor units for a `fixed` spend, `0` for a `metered` or `free` one. ⛔ A `0` here does
                not mean free — read `pricing`.
            currency (str):  Example: USD.
            customer_initiated (bool): False for platform surfaces (`staff_agent`, `triage`) which run on our own scope and
                never debit a customer. They are listed so anyone reconciling a usage row has one vocabulary, and flagged so a
                "what your credit buys" list can exclude them.
    """

    code: str
    typical_charge_micros: int
    pricing: AiCreditSpendPricing
    price_minor: int
    currency: str
    customer_initiated: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        typical_charge_micros = self.typical_charge_micros

        pricing = self.pricing.value

        price_minor = self.price_minor

        currency = self.currency

        customer_initiated = self.customer_initiated

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "typical_charge_micros": typical_charge_micros,
                "pricing": pricing,
                "price_minor": price_minor,
                "currency": currency,
                "customer_initiated": customer_initiated,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        typical_charge_micros = d.pop("typical_charge_micros")

        pricing = AiCreditSpendPricing(d.pop("pricing"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        customer_initiated = d.pop("customer_initiated")

        ai_credit_spend = cls(
            code=code,
            typical_charge_micros=typical_charge_micros,
            pricing=pricing,
            price_minor=price_minor,
            currency=currency,
            customer_initiated=customer_initiated,
        )

        ai_credit_spend.additional_properties = d
        return ai_credit_spend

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
