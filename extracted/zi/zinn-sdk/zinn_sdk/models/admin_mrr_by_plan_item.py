from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminMrrByPlanItem")


@_attrs_define
class AdminMrrByPlanItem:
    """
    Attributes:
        product_line (str): `recurring_charge` for scheduled recurring charges.
        plan (str):
        currency (str):
        interval (str):
        count (int):
        monthly_minor (int): Per month
        usd_minor (int | None):
    """

    product_line: str
    plan: str
    currency: str
    interval: str
    count: int
    monthly_minor: int
    usd_minor: int | None

    def to_dict(self) -> dict[str, Any]:
        product_line = self.product_line

        plan = self.plan

        currency = self.currency

        interval = self.interval

        count = self.count

        monthly_minor = self.monthly_minor

        usd_minor: int | None
        usd_minor = self.usd_minor

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "product_line": product_line,
                "plan": plan,
                "currency": currency,
                "interval": interval,
                "count": count,
                "monthly_minor": monthly_minor,
                "usd_minor": usd_minor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_line = d.pop("product_line")

        plan = d.pop("plan")

        currency = d.pop("currency")

        interval = d.pop("interval")

        count = d.pop("count")

        monthly_minor = d.pop("monthly_minor")

        def _parse_usd_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        usd_minor = _parse_usd_minor(d.pop("usd_minor"))

        admin_mrr_by_plan_item = cls(
            product_line=product_line,
            plan=plan,
            currency=currency,
            interval=interval,
            count=count,
            monthly_minor=monthly_minor,
            usd_minor=usd_minor,
        )

        return admin_mrr_by_plan_item
