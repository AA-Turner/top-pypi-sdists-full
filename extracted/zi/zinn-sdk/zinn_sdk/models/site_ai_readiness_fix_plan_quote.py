from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_ai_readiness_fix_plan_quote_billing import SiteAiReadinessFixPlanQuoteBilling

T = TypeVar("T", bound="SiteAiReadinessFixPlanQuote")


@_attrs_define
class SiteAiReadinessFixPlanQuote:
    """
    Attributes:
        changes (int):
        free (int):
        cannot_fix (int):
        max_cost_usd_micros (int | None): Worst case for all paid changes in integer USD micros; null when unknown.
        paid_by (str): Who pays (credits, plan allowance or own key), or empty.
        payable (bool):
        reason (str):
        billing (SiteAiReadinessFixPlanQuoteBilling):
    """

    changes: int
    free: int
    cannot_fix: int
    max_cost_usd_micros: int | None
    paid_by: str
    payable: bool
    reason: str
    billing: SiteAiReadinessFixPlanQuoteBilling
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        changes = self.changes

        free = self.free

        cannot_fix = self.cannot_fix

        max_cost_usd_micros: int | None
        max_cost_usd_micros = self.max_cost_usd_micros

        paid_by = self.paid_by

        payable = self.payable

        reason = self.reason

        billing = self.billing.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "changes": changes,
                "free": free,
                "cannot_fix": cannot_fix,
                "max_cost_usd_micros": max_cost_usd_micros,
                "paid_by": paid_by,
                "payable": payable,
                "reason": reason,
                "billing": billing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        changes = d.pop("changes")

        free = d.pop("free")

        cannot_fix = d.pop("cannot_fix")

        def _parse_max_cost_usd_micros(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        max_cost_usd_micros = _parse_max_cost_usd_micros(d.pop("max_cost_usd_micros"))

        paid_by = d.pop("paid_by")

        payable = d.pop("payable")

        reason = d.pop("reason")

        billing = SiteAiReadinessFixPlanQuoteBilling(d.pop("billing"))

        site_ai_readiness_fix_plan_quote = cls(
            changes=changes,
            free=free,
            cannot_fix=cannot_fix,
            max_cost_usd_micros=max_cost_usd_micros,
            paid_by=paid_by,
            payable=payable,
            reason=reason,
            billing=billing,
        )

        site_ai_readiness_fix_plan_quote.additional_properties = d
        return site_ai_readiness_fix_plan_quote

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
