from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RevenueAnalyticsFunnelItem")


@_attrs_define
class RevenueAnalyticsFunnelItem:
    """
    Attributes:
        key (str):
        signups (int):
        trials_started (int):
        trials_converted (int):
        first_payments (int):
        payments (int):
        revenue_usd_minor (int):
        signup_to_paying_bp (int):
        trial_to_paying_bp (int):
    """

    key: str
    signups: int
    trials_started: int
    trials_converted: int
    first_payments: int
    payments: int
    revenue_usd_minor: int
    signup_to_paying_bp: int
    trial_to_paying_bp: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        signups = self.signups

        trials_started = self.trials_started

        trials_converted = self.trials_converted

        first_payments = self.first_payments

        payments = self.payments

        revenue_usd_minor = self.revenue_usd_minor

        signup_to_paying_bp = self.signup_to_paying_bp

        trial_to_paying_bp = self.trial_to_paying_bp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "signups": signups,
                "trials_started": trials_started,
                "trials_converted": trials_converted,
                "first_payments": first_payments,
                "payments": payments,
                "revenue_usd_minor": revenue_usd_minor,
                "signup_to_paying_bp": signup_to_paying_bp,
                "trial_to_paying_bp": trial_to_paying_bp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        signups = d.pop("signups")

        trials_started = d.pop("trials_started")

        trials_converted = d.pop("trials_converted")

        first_payments = d.pop("first_payments")

        payments = d.pop("payments")

        revenue_usd_minor = d.pop("revenue_usd_minor")

        signup_to_paying_bp = d.pop("signup_to_paying_bp")

        trial_to_paying_bp = d.pop("trial_to_paying_bp")

        revenue_analytics_funnel_item = cls(
            key=key,
            signups=signups,
            trials_started=trials_started,
            trials_converted=trials_converted,
            first_payments=first_payments,
            payments=payments,
            revenue_usd_minor=revenue_usd_minor,
            signup_to_paying_bp=signup_to_paying_bp,
            trial_to_paying_bp=trial_to_paying_bp,
        )

        revenue_analytics_funnel_item.additional_properties = d
        return revenue_analytics_funnel_item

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
