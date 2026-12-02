from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BusinessLineMetrics")


@_attrs_define
class BusinessLineMetrics:
    """
    Attributes:
        line_code (str): The product line's code. Empty string on the platform total row.
        line_name (str):
        mrr_minor (int):
        arr_minor (int):
        active_subscriptions (int):
        trialing (int): Trials running now (`billing.Trial` ACTIVE).
        churned (int): Cancelled AND expired — a lapsed subscription is a lost customer.
        trials_started (int): Trials STARTED in the window (the window's trial cohort, DAY-0724).
        trials_converted (int): Of the window's trial cohort, trials that turned paid (converted at expiry, bought
            during the trial, or bought after it ended).
        trials_ended_unpaid (int): Of the window's trial cohort, trials that expired or were cancelled unpaid.
        upgrades (int):
        downgrades (int):
        revenue_minor (int):
        margin_minor (int): Sell minus cost, on the lines that record a cost. Only domain lines capture
            `registrar_cost_minor` today, so this is honest about domains and silent about hosting rather than inventing a
            cost of goods we do not hold.
        domains_registered (int):
        domains_renewed (int):
        domains_transferred (int):
        churn_rate (str): A decimal STRING, e.g. `0.6667`. Zero when there is nothing to divide.
        trial_conversion_rate (str): Decimal STRING: converted / (converted + ended unpaid) over the window's trial
            cohort; running trials are in neither side. Zero when there is nothing to divide.
    """

    line_code: str
    line_name: str
    mrr_minor: int
    arr_minor: int
    active_subscriptions: int
    trialing: int
    churned: int
    trials_started: int
    trials_converted: int
    trials_ended_unpaid: int
    upgrades: int
    downgrades: int
    revenue_minor: int
    margin_minor: int
    domains_registered: int
    domains_renewed: int
    domains_transferred: int
    churn_rate: str
    trial_conversion_rate: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        line_code = self.line_code

        line_name = self.line_name

        mrr_minor = self.mrr_minor

        arr_minor = self.arr_minor

        active_subscriptions = self.active_subscriptions

        trialing = self.trialing

        churned = self.churned

        trials_started = self.trials_started

        trials_converted = self.trials_converted

        trials_ended_unpaid = self.trials_ended_unpaid

        upgrades = self.upgrades

        downgrades = self.downgrades

        revenue_minor = self.revenue_minor

        margin_minor = self.margin_minor

        domains_registered = self.domains_registered

        domains_renewed = self.domains_renewed

        domains_transferred = self.domains_transferred

        churn_rate = self.churn_rate

        trial_conversion_rate = self.trial_conversion_rate

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line_code": line_code,
                "line_name": line_name,
                "mrr_minor": mrr_minor,
                "arr_minor": arr_minor,
                "active_subscriptions": active_subscriptions,
                "trialing": trialing,
                "churned": churned,
                "trials_started": trials_started,
                "trials_converted": trials_converted,
                "trials_ended_unpaid": trials_ended_unpaid,
                "upgrades": upgrades,
                "downgrades": downgrades,
                "revenue_minor": revenue_minor,
                "margin_minor": margin_minor,
                "domains_registered": domains_registered,
                "domains_renewed": domains_renewed,
                "domains_transferred": domains_transferred,
                "churn_rate": churn_rate,
                "trial_conversion_rate": trial_conversion_rate,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        line_code = d.pop("line_code")

        line_name = d.pop("line_name")

        mrr_minor = d.pop("mrr_minor")

        arr_minor = d.pop("arr_minor")

        active_subscriptions = d.pop("active_subscriptions")

        trialing = d.pop("trialing")

        churned = d.pop("churned")

        trials_started = d.pop("trials_started")

        trials_converted = d.pop("trials_converted")

        trials_ended_unpaid = d.pop("trials_ended_unpaid")

        upgrades = d.pop("upgrades")

        downgrades = d.pop("downgrades")

        revenue_minor = d.pop("revenue_minor")

        margin_minor = d.pop("margin_minor")

        domains_registered = d.pop("domains_registered")

        domains_renewed = d.pop("domains_renewed")

        domains_transferred = d.pop("domains_transferred")

        churn_rate = d.pop("churn_rate")

        trial_conversion_rate = d.pop("trial_conversion_rate")

        business_line_metrics = cls(
            line_code=line_code,
            line_name=line_name,
            mrr_minor=mrr_minor,
            arr_minor=arr_minor,
            active_subscriptions=active_subscriptions,
            trialing=trialing,
            churned=churned,
            trials_started=trials_started,
            trials_converted=trials_converted,
            trials_ended_unpaid=trials_ended_unpaid,
            upgrades=upgrades,
            downgrades=downgrades,
            revenue_minor=revenue_minor,
            margin_minor=margin_minor,
            domains_registered=domains_registered,
            domains_renewed=domains_renewed,
            domains_transferred=domains_transferred,
            churn_rate=churn_rate,
            trial_conversion_rate=trial_conversion_rate,
        )

        business_line_metrics.additional_properties = d
        return business_line_metrics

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
