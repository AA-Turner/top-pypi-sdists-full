from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ledger_plan_cost_interval import LedgerPlanCostInterval

if TYPE_CHECKING:
    from ..models.ledger_price import LedgerPrice


T = TypeVar("T", bound="LedgerPlan")


@_attrs_define
class LedgerPlan:
    """
    Attributes:
        code (str):
        name (str):
        is_active (bool):
        prices (list[LedgerPrice]):
        cost_minor (int | None): What this plan costs US, per `cost_interval`, in `cost_currency`. **Null means nobody
            has entered one** and must render as unknown — zero is a different claim (the plan is free to serve at the
            margin) and is authored deliberately on the managed shared range, whose reseller account is a flat fee with
            unlimited packages.
        cost_currency (str):
        cost_interval (LedgerPlanCostInterval):
        cost_note (str):
        margin_pct (float | None): Contribution margin against the monthly USD list price, derived not stored. Null when
            the cost is unknown, the price is not positive, or the cost interval cannot be reduced to a month — a comparison
            of a monthly cost against an annual price is a 12x error that produces a plausible margin, and a plausible one
            is the dangerous kind.
        active_count (int): Live subscriptions (active or trialing) across every tenant, counted over ALL of the plan's
            versions — a customer on the version they bought is still a customer.
        deploy_target (str):
        deploy_label (str): The human name for where it deploys, in the owner's vocabulary — `20i`, `PBN Line`, `Main
            Fleet`, `20i Managed Cloud · AWS`. Derived from the plan's own provisioning entitlements, never from the line's
            name.
        package_type (str):
        compute_spec (str):
    """

    code: str
    name: str
    is_active: bool
    prices: list[LedgerPrice]
    cost_minor: int | None
    cost_currency: str
    cost_interval: LedgerPlanCostInterval
    cost_note: str
    margin_pct: float | None
    active_count: int
    deploy_target: str
    deploy_label: str
    package_type: str
    compute_spec: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        is_active = self.is_active

        prices = []
        for prices_item_data in self.prices:
            prices_item = prices_item_data.to_dict()
            prices.append(prices_item)

        cost_minor: int | None
        cost_minor = self.cost_minor

        cost_currency = self.cost_currency

        cost_interval = self.cost_interval.value

        cost_note = self.cost_note

        margin_pct: float | None
        margin_pct = self.margin_pct

        active_count = self.active_count

        deploy_target = self.deploy_target

        deploy_label = self.deploy_label

        package_type = self.package_type

        compute_spec = self.compute_spec

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "is_active": is_active,
                "prices": prices,
                "cost_minor": cost_minor,
                "cost_currency": cost_currency,
                "cost_interval": cost_interval,
                "cost_note": cost_note,
                "margin_pct": margin_pct,
                "active_count": active_count,
                "deploy_target": deploy_target,
                "deploy_label": deploy_label,
                "package_type": package_type,
                "compute_spec": compute_spec,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ledger_price import LedgerPrice  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        is_active = d.pop("is_active")

        prices = []
        _prices = d.pop("prices")
        for prices_item_data in _prices:
            prices_item = LedgerPrice.from_dict(prices_item_data)

            prices.append(prices_item)

        def _parse_cost_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        cost_minor = _parse_cost_minor(d.pop("cost_minor"))

        cost_currency = d.pop("cost_currency")

        cost_interval = LedgerPlanCostInterval(d.pop("cost_interval"))

        cost_note = d.pop("cost_note")

        def _parse_margin_pct(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        margin_pct = _parse_margin_pct(d.pop("margin_pct"))

        active_count = d.pop("active_count")

        deploy_target = d.pop("deploy_target")

        deploy_label = d.pop("deploy_label")

        package_type = d.pop("package_type")

        compute_spec = d.pop("compute_spec")

        ledger_plan = cls(
            code=code,
            name=name,
            is_active=is_active,
            prices=prices,
            cost_minor=cost_minor,
            cost_currency=cost_currency,
            cost_interval=cost_interval,
            cost_note=cost_note,
            margin_pct=margin_pct,
            active_count=active_count,
            deploy_target=deploy_target,
            deploy_label=deploy_label,
            package_type=package_type,
            compute_spec=compute_spec,
        )

        ledger_plan.additional_properties = d
        return ledger_plan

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
