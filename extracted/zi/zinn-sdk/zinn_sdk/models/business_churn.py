from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.business_movements import BusinessMovements


T = TypeVar("T", bound="BusinessChurn")


@_attrs_define
class BusinessChurn:
    """Org-level, windowed churn, net of moves. **An organisation that held a live paying subscription at the START of the
    window and holds none at the END of it.** A plan change, a product-line move, a currency change and a payment-method
    switch all leave the org in both sets, so none of them is a loss.
    ⛔ The counts ship BESIDE the rate deliberately. A rate alone is not reportable: production rendered `71.4%` from
    five cancelled subscription ROWS and two live ones on a platform that has never taken a payment, and anybody who
    could see the two numbers next to the percentage would have known instantly that it meant nothing.

        Attributes:
            retained_at_start (int): Organisations paying at the start of the window — the DENOMINATOR of `churn_rate`.
            retained_at_end (int):
            churned_orgs (int):
            new_orgs (int):
            survived_orgs (int): In BOTH sets — the organisations a move would previously have counted as a loss.
            churned_mrr_minor (int):
            new_mrr_minor (int): Reported separately from `churned_mrr_minor`, never netted: a month that lost one large
                customer and won ten small ones is not the same business as a flat month, and a single net figure says it is.
            retained_mrr_minor (int):
            churn_rate (str): Decimal STRING. Zero when nothing was there to divide, never `100%` from one departure.
            net_retention_rate (str):
            movements (BusinessMovements): Customers who MOVED rather than left (W26-K). Owner, 2026-08-24: *"allowing for
                people that switch between payment methods as that is not churn is just billing to different methods"*. Every
                counter here is an event that used to inflate the churn figure and now does not — kept in its own right so
                fixing churn costs none of the information he also asked for in the same breath.
    """

    retained_at_start: int
    retained_at_end: int
    churned_orgs: int
    new_orgs: int
    survived_orgs: int
    churned_mrr_minor: int
    new_mrr_minor: int
    retained_mrr_minor: int
    churn_rate: str
    net_retention_rate: str
    movements: BusinessMovements
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        retained_at_start = self.retained_at_start

        retained_at_end = self.retained_at_end

        churned_orgs = self.churned_orgs

        new_orgs = self.new_orgs

        survived_orgs = self.survived_orgs

        churned_mrr_minor = self.churned_mrr_minor

        new_mrr_minor = self.new_mrr_minor

        retained_mrr_minor = self.retained_mrr_minor

        churn_rate = self.churn_rate

        net_retention_rate = self.net_retention_rate

        movements = self.movements.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "retained_at_start": retained_at_start,
                "retained_at_end": retained_at_end,
                "churned_orgs": churned_orgs,
                "new_orgs": new_orgs,
                "survived_orgs": survived_orgs,
                "churned_mrr_minor": churned_mrr_minor,
                "new_mrr_minor": new_mrr_minor,
                "retained_mrr_minor": retained_mrr_minor,
                "churn_rate": churn_rate,
                "net_retention_rate": net_retention_rate,
                "movements": movements,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.business_movements import BusinessMovements  # noqa: PLC0415

        d = dict(src_dict)
        retained_at_start = d.pop("retained_at_start")

        retained_at_end = d.pop("retained_at_end")

        churned_orgs = d.pop("churned_orgs")

        new_orgs = d.pop("new_orgs")

        survived_orgs = d.pop("survived_orgs")

        churned_mrr_minor = d.pop("churned_mrr_minor")

        new_mrr_minor = d.pop("new_mrr_minor")

        retained_mrr_minor = d.pop("retained_mrr_minor")

        churn_rate = d.pop("churn_rate")

        net_retention_rate = d.pop("net_retention_rate")

        movements = BusinessMovements.from_dict(d.pop("movements"))

        business_churn = cls(
            retained_at_start=retained_at_start,
            retained_at_end=retained_at_end,
            churned_orgs=churned_orgs,
            new_orgs=new_orgs,
            survived_orgs=survived_orgs,
            churned_mrr_minor=churned_mrr_minor,
            new_mrr_minor=new_mrr_minor,
            retained_mrr_minor=retained_mrr_minor,
            churn_rate=churn_rate,
            net_retention_rate=net_retention_rate,
            movements=movements,
        )

        business_churn.additional_properties = d
        return business_churn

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
