from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RenewalCreditShortfall")


@_attrs_define
class RenewalCreditShortfall:
    """A credit-paid renewal the credit will not cover. Integer minor units.

    Attributes:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plan_name (str):
        due_at (datetime.datetime):
        amount_minor (int): The renewal's gross (including tax), in minor units.
        shortfall_minor (int): What the credit is short of the gross, in minor units.
        currency (str):
        topup_path (str): The dashboard route that opens the top-up with the shortfall filled in.
    """

    subscription_id: UUID
    plan_name: str
    due_at: datetime.datetime
    amount_minor: int
    shortfall_minor: int
    currency: str
    topup_path: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription_id = str(self.subscription_id)

        plan_name = self.plan_name

        due_at = self.due_at.isoformat()

        amount_minor = self.amount_minor

        shortfall_minor = self.shortfall_minor

        currency = self.currency

        topup_path = self.topup_path

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "plan_name": plan_name,
                "due_at": due_at,
                "amount_minor": amount_minor,
                "shortfall_minor": shortfall_minor,
                "currency": currency,
                "topup_path": topup_path,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        plan_name = d.pop("plan_name")

        due_at = datetime.datetime.fromisoformat(d.pop("due_at"))

        amount_minor = d.pop("amount_minor")

        shortfall_minor = d.pop("shortfall_minor")

        currency = d.pop("currency")

        topup_path = d.pop("topup_path")

        renewal_credit_shortfall = cls(
            subscription_id=subscription_id,
            plan_name=plan_name,
            due_at=due_at,
            amount_minor=amount_minor,
            shortfall_minor=shortfall_minor,
            currency=currency,
            topup_path=topup_path,
        )

        renewal_credit_shortfall.additional_properties = d
        return renewal_credit_shortfall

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
