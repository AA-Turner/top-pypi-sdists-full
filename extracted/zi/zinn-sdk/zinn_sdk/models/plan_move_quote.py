from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PlanMoveQuote")


@_attrs_define
class PlanMoveQuote:
    """A prorated plan-change quote, in integer minor units of `currency`. Exactly one of `total_minor` and `credit_minor`
    is non-zero, or neither is: a move that costs money charges `total_minor` now, and a move that returns money credits
    `credit_minor` to the account.

        Attributes:
            total_minor (int): Charged now — the net difference plus its tax. Never negative. Example: 812.
            credit_minor (int): Returned as account credit. Never negative. Example: 0.
            currency (str):  Example: USD.
            tax_minor (int | Unset): The tax inside `total_minor`, computed on the net difference. Example: 135.
    """

    total_minor: int
    credit_minor: int
    currency: str
    tax_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total_minor = self.total_minor

        credit_minor = self.credit_minor

        currency = self.currency

        tax_minor = self.tax_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total_minor": total_minor,
                "credit_minor": credit_minor,
                "currency": currency,
            }
        )
        if tax_minor is not UNSET:
            field_dict["tax_minor"] = tax_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total_minor = d.pop("total_minor")

        credit_minor = d.pop("credit_minor")

        currency = d.pop("currency")

        tax_minor = d.pop("tax_minor", UNSET)

        plan_move_quote = cls(
            total_minor=total_minor,
            credit_minor=credit_minor,
            currency=currency,
            tax_minor=tax_minor,
        )

        plan_move_quote.additional_properties = d
        return plan_move_quote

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
