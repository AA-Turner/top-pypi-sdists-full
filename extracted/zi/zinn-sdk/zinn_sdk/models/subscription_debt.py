from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="SubscriptionDebt")


@_attrs_define
class SubscriptionDebt:
    """
    Attributes:
        amount (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        owed_from (datetime.datetime):
        owed_until (datetime.datetime):
    """

    amount: MoneyAmount
    owed_from: datetime.datetime
    owed_until: datetime.datetime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount = self.amount.to_dict()

        owed_from = self.owed_from.isoformat()

        owed_until = self.owed_until.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount": amount,
                "owed_from": owed_from,
                "owed_until": owed_until,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        amount = MoneyAmount.from_dict(d.pop("amount"))

        owed_from = datetime.datetime.fromisoformat(d.pop("owed_from"))

        owed_until = datetime.datetime.fromisoformat(d.pop("owed_until"))

        subscription_debt = cls(
            amount=amount,
            owed_from=owed_from,
            owed_until=owed_until,
        )

        subscription_debt.additional_properties = d
        return subscription_debt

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
