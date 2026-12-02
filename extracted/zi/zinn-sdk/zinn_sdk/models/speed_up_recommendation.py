from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SpeedUpRecommendation")


@_attrs_define
class SpeedUpRecommendation:
    """Which optimisation tier to lead with for this site, and the evidence for it (docs/85 §7).

    Before this, the speed-up offer fired on a traffic-light band alone while the platform stored ranked, quantified,
    priced-in-milliseconds opportunities and read none of them.

        Attributes:
            eligible (bool): False for a stack no tier applies to (`static`, `node` — every unit of work in all three tiers
                is work on a dynamic application), and for a site we have no named problems for.

                ⚠️ It does **not** mean "the site is fine". Whether to offer at all is still decided by the measured `poor`
                band; this decides *which* tier.
            tier_code (str): An extras catalogue code — `site_speedup_standard`, `site_speedup_commerce`,
                `site_speedup_complex`. Empty when not eligible.

                A WooCommerce site is **never** offered the standard tier: on those sites caching everything is the bug, and a
                customer who buys tier 1 for a WooCommerce site is a refund and a bad review. Example: site_speedup_commerce.
            reason_audit_ids (list[str]): The audit ids the recommendation rests on, so the offer names the actual problem
                instead of selling against a red pill.
            estimated_savings_ms (int): Total quantified saving across the customer's own opportunities.

                ⛔ Sums `owner: site` rows **only**. Quoting a saving that included our own TTFB, and then selling dev time
                against it, would be the same defect as rendering "Improve server response times" on their dashboard — with a
                price attached.
    """

    eligible: bool
    tier_code: str
    reason_audit_ids: list[str]
    estimated_savings_ms: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        eligible = self.eligible

        tier_code = self.tier_code

        reason_audit_ids = self.reason_audit_ids

        estimated_savings_ms = self.estimated_savings_ms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "eligible": eligible,
                "tier_code": tier_code,
                "reason_audit_ids": reason_audit_ids,
                "estimated_savings_ms": estimated_savings_ms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        eligible = d.pop("eligible")

        tier_code = d.pop("tier_code")

        reason_audit_ids = cast(list[str], d.pop("reason_audit_ids"))

        estimated_savings_ms = d.pop("estimated_savings_ms")

        speed_up_recommendation = cls(
            eligible=eligible,
            tier_code=tier_code,
            reason_audit_ids=reason_audit_ids,
            estimated_savings_ms=estimated_savings_ms,
        )

        speed_up_recommendation.additional_properties = d
        return speed_up_recommendation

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
