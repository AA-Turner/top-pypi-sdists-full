from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="ComputeAddOnLedgerRowMarginMinorItem")


@_attrs_define
class ComputeAddOnLedgerRowMarginMinorItem:
    """
    Attributes:
        currency (str):
        amount_minor (int | None):
    """

    currency: str
    amount_minor: int | None

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        amount_minor: int | None
        amount_minor = self.amount_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "currency": currency,
                "amount_minor": amount_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        currency = d.pop("currency")

        def _parse_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        amount_minor = _parse_amount_minor(d.pop("amount_minor"))

        compute_add_on_ledger_row_margin_minor_item = cls(
            currency=currency,
            amount_minor=amount_minor,
        )

        return compute_add_on_ledger_row_margin_minor_item
