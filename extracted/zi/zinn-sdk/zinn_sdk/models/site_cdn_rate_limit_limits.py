from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteCdnRateLimitLimits")


@_attrs_define
class SiteCdnRateLimitLimits:
    """
    Attributes:
        plan (str):  Example: free.
        max_rules (int):  Example: 1.
        used_elsewhere (int):  Example: 0.
        available_rules (int):  Example: 1.
        periods (list[int]):  Example: [10].
        timeouts (list[int]):  Example: [10].
        actions (list[str]):  Example: ['block'].
    """

    plan: str
    max_rules: int
    used_elsewhere: int
    available_rules: int
    periods: list[int]
    timeouts: list[int]
    actions: list[str]

    def to_dict(self) -> dict[str, Any]:
        plan = self.plan

        max_rules = self.max_rules

        used_elsewhere = self.used_elsewhere

        available_rules = self.available_rules

        periods = self.periods

        timeouts = self.timeouts

        actions = self.actions

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plan": plan,
                "max_rules": max_rules,
                "used_elsewhere": used_elsewhere,
                "available_rules": available_rules,
                "periods": periods,
                "timeouts": timeouts,
                "actions": actions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plan = d.pop("plan")

        max_rules = d.pop("max_rules")

        used_elsewhere = d.pop("used_elsewhere")

        available_rules = d.pop("available_rules")

        periods = cast(list[int], d.pop("periods"))

        timeouts = cast(list[int], d.pop("timeouts"))

        actions = cast(list[str], d.pop("actions"))

        site_cdn_rate_limit_limits = cls(
            plan=plan,
            max_rules=max_rules,
            used_elsewhere=used_elsewhere,
            available_rules=available_rules,
            periods=periods,
            timeouts=timeouts,
            actions=actions,
        )

        return site_cdn_rate_limit_limits
