from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.open_wallet_pay_pal_top_up_subscription_body_schedule import OpenWalletPayPalTopUpSubscriptionBodySchedule

T = TypeVar("T", bound="OpenWalletPayPalTopUpSubscriptionBody")


@_attrs_define
class OpenWalletPayPalTopUpSubscriptionBody:
    """
    Attributes:
        amount_minor (int): Credit added on each payment, in minor units of `currency`. Below the automatic top-up
            minimum is a 422.
        schedule (OpenWalletPayPalTopUpSubscriptionBodySchedule):
    """

    amount_minor: int
    schedule: OpenWalletPayPalTopUpSubscriptionBodySchedule
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        amount_minor = self.amount_minor

        schedule = self.schedule.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "amount_minor": amount_minor,
                "schedule": schedule,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        amount_minor = d.pop("amount_minor")

        schedule = OpenWalletPayPalTopUpSubscriptionBodySchedule(d.pop("schedule"))

        open_wallet_pay_pal_top_up_subscription_body = cls(
            amount_minor=amount_minor,
            schedule=schedule,
        )

        open_wallet_pay_pal_top_up_subscription_body.additional_properties = d
        return open_wallet_pay_pal_top_up_subscription_body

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
