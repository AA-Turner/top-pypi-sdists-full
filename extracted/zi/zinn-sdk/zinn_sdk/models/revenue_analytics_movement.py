from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RevenueAnalyticsMovement")


@_attrs_define
class RevenueAnalyticsMovement:
    """
    Attributes:
        month (datetime.date): The first day of the month this row closes.
        key (str):
        start_mrr_usd_minor (int):
        new_mrr_usd_minor (int):
        reactivation_mrr_usd_minor (int):
        expansion_mrr_usd_minor (int):
        contraction_mrr_usd_minor (int):
        churn_mrr_usd_minor (int):
        end_mrr_usd_minor (int):
        start_accounts (int):
        end_accounts (int):
        gained_accounts (int):
        churned_accounts (int):
        arpa_usd_minor (int):
        churn_rate_bp (int): Basis points; 10000 = 100%.
    """

    month: datetime.date
    key: str
    start_mrr_usd_minor: int
    new_mrr_usd_minor: int
    reactivation_mrr_usd_minor: int
    expansion_mrr_usd_minor: int
    contraction_mrr_usd_minor: int
    churn_mrr_usd_minor: int
    end_mrr_usd_minor: int
    start_accounts: int
    end_accounts: int
    gained_accounts: int
    churned_accounts: int
    arpa_usd_minor: int
    churn_rate_bp: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        month = self.month.isoformat()

        key = self.key

        start_mrr_usd_minor = self.start_mrr_usd_minor

        new_mrr_usd_minor = self.new_mrr_usd_minor

        reactivation_mrr_usd_minor = self.reactivation_mrr_usd_minor

        expansion_mrr_usd_minor = self.expansion_mrr_usd_minor

        contraction_mrr_usd_minor = self.contraction_mrr_usd_minor

        churn_mrr_usd_minor = self.churn_mrr_usd_minor

        end_mrr_usd_minor = self.end_mrr_usd_minor

        start_accounts = self.start_accounts

        end_accounts = self.end_accounts

        gained_accounts = self.gained_accounts

        churned_accounts = self.churned_accounts

        arpa_usd_minor = self.arpa_usd_minor

        churn_rate_bp = self.churn_rate_bp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "month": month,
                "key": key,
                "start_mrr_usd_minor": start_mrr_usd_minor,
                "new_mrr_usd_minor": new_mrr_usd_minor,
                "reactivation_mrr_usd_minor": reactivation_mrr_usd_minor,
                "expansion_mrr_usd_minor": expansion_mrr_usd_minor,
                "contraction_mrr_usd_minor": contraction_mrr_usd_minor,
                "churn_mrr_usd_minor": churn_mrr_usd_minor,
                "end_mrr_usd_minor": end_mrr_usd_minor,
                "start_accounts": start_accounts,
                "end_accounts": end_accounts,
                "gained_accounts": gained_accounts,
                "churned_accounts": churned_accounts,
                "arpa_usd_minor": arpa_usd_minor,
                "churn_rate_bp": churn_rate_bp,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        month = datetime.date.fromisoformat(d.pop("month"))

        key = d.pop("key")

        start_mrr_usd_minor = d.pop("start_mrr_usd_minor")

        new_mrr_usd_minor = d.pop("new_mrr_usd_minor")

        reactivation_mrr_usd_minor = d.pop("reactivation_mrr_usd_minor")

        expansion_mrr_usd_minor = d.pop("expansion_mrr_usd_minor")

        contraction_mrr_usd_minor = d.pop("contraction_mrr_usd_minor")

        churn_mrr_usd_minor = d.pop("churn_mrr_usd_minor")

        end_mrr_usd_minor = d.pop("end_mrr_usd_minor")

        start_accounts = d.pop("start_accounts")

        end_accounts = d.pop("end_accounts")

        gained_accounts = d.pop("gained_accounts")

        churned_accounts = d.pop("churned_accounts")

        arpa_usd_minor = d.pop("arpa_usd_minor")

        churn_rate_bp = d.pop("churn_rate_bp")

        revenue_analytics_movement = cls(
            month=month,
            key=key,
            start_mrr_usd_minor=start_mrr_usd_minor,
            new_mrr_usd_minor=new_mrr_usd_minor,
            reactivation_mrr_usd_minor=reactivation_mrr_usd_minor,
            expansion_mrr_usd_minor=expansion_mrr_usd_minor,
            contraction_mrr_usd_minor=contraction_mrr_usd_minor,
            churn_mrr_usd_minor=churn_mrr_usd_minor,
            end_mrr_usd_minor=end_mrr_usd_minor,
            start_accounts=start_accounts,
            end_accounts=end_accounts,
            gained_accounts=gained_accounts,
            churned_accounts=churned_accounts,
            arpa_usd_minor=arpa_usd_minor,
            churn_rate_bp=churn_rate_bp,
        )

        revenue_analytics_movement.additional_properties = d
        return revenue_analytics_movement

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
