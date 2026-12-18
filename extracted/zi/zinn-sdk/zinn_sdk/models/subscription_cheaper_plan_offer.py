from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SubscriptionCheaperPlanOffer")


@_attrs_define
class SubscriptionCheaperPlanOffer:
    """
    Attributes:
        plan_version_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        plan_code (str):
        plan_name (str):
        price_minor (int): This plan's price per period, minor units.
        currency (str):
        interval (str):
        saving_minor (int): Current price minus this price, per period, minor units. Always positive.
        total_minor (int): Charged now by the change; send as expected_total_minor.
        credit_minor (int): Returned as account credit now by the change.
    """

    plan_version_id: UUID
    plan_code: str
    plan_name: str
    price_minor: int
    currency: str
    interval: str
    saving_minor: int
    total_minor: int
    credit_minor: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan_version_id = str(self.plan_version_id)

        plan_code = self.plan_code

        plan_name = self.plan_name

        price_minor = self.price_minor

        currency = self.currency

        interval = self.interval

        saving_minor = self.saving_minor

        total_minor = self.total_minor

        credit_minor = self.credit_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan_version_id": plan_version_id,
                "plan_code": plan_code,
                "plan_name": plan_name,
                "price_minor": price_minor,
                "currency": currency,
                "interval": interval,
                "saving_minor": saving_minor,
                "total_minor": total_minor,
                "credit_minor": credit_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan_version_id = UUID(d.pop("plan_version_id"))

        plan_code = d.pop("plan_code")

        plan_name = d.pop("plan_name")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        interval = d.pop("interval")

        saving_minor = d.pop("saving_minor")

        total_minor = d.pop("total_minor")

        credit_minor = d.pop("credit_minor")

        subscription_cheaper_plan_offer = cls(
            plan_version_id=plan_version_id,
            plan_code=plan_code,
            plan_name=plan_name,
            price_minor=price_minor,
            currency=currency,
            interval=interval,
            saving_minor=saving_minor,
            total_minor=total_minor,
            credit_minor=credit_minor,
        )

        subscription_cheaper_plan_offer.additional_properties = d
        return subscription_cheaper_plan_offer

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
