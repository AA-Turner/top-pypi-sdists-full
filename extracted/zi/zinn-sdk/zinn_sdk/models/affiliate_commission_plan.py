from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_commission_plan_plan import AffiliateCommissionPlanPlan
from ..types import UNSET, Unset

T = TypeVar("T", bound="AffiliateCommissionPlan")


@_attrs_define
class AffiliateCommissionPlan:
    """One of the two lines an affiliate may choose. Served by the engine so a console can never carry a stale copy of a
    rate the customer was shown before signing up.

        Attributes:
            plan (AffiliateCommissionPlanPlan):
            rate_bps (int): The rate in basis points — 2000 is 20%.
            is_lifetime (bool):
            duration_months (int | None | Unset): How many months a referral earns for. `null` means the plan never stops
                earning; it does **not** mean "unset".
    """

    plan: AffiliateCommissionPlanPlan
    rate_bps: int
    is_lifetime: bool
    duration_months: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        plan = self.plan.value

        rate_bps = self.rate_bps

        is_lifetime = self.is_lifetime

        duration_months: int | None | Unset
        if isinstance(self.duration_months, Unset):
            duration_months = UNSET
        else:
            duration_months = self.duration_months

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "plan": plan,
                "rate_bps": rate_bps,
                "is_lifetime": is_lifetime,
            }
        )
        if duration_months is not UNSET:
            field_dict["duration_months"] = duration_months

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan = AffiliateCommissionPlanPlan(d.pop("plan"))

        rate_bps = d.pop("rate_bps")

        is_lifetime = d.pop("is_lifetime")

        def _parse_duration_months(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_months = _parse_duration_months(d.pop("duration_months", UNSET))

        affiliate_commission_plan = cls(
            plan=plan,
            rate_bps=rate_bps,
            is_lifetime=is_lifetime,
            duration_months=duration_months,
        )

        affiliate_commission_plan.additional_properties = d
        return affiliate_commission_plan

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
