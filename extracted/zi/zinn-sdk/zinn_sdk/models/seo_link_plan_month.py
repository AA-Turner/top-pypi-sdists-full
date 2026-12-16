from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_link_plan_month_anchor_plan import SeoLinkPlanMonthAnchorPlan
    from ..models.seo_link_plan_month_page_split import SeoLinkPlanMonthPageSplit
    from ..models.seo_link_plan_month_targets import SeoLinkPlanMonthTargets


T = TypeVar("T", bound="SeoLinkPlanMonth")


@_attrs_define
class SeoLinkPlanMonth:
    """
    Attributes:
        month (str): `YYYY-MM`.
        budget (int): New referring domains planned this month.
        cap (int): The hard cap the budget can never exceed.
        reason (str): Why the budget is what it is: `ramp`, `capped`, `gap`, `gap_closed`, `rank_drop`,
            `paused_by_staff`, `not_in_good_standing`, `no_data` or `cost_cap`.
        referring_domains (int): Referring domains measured live.
        targets (SeoLinkPlanMonthTargets): Per keyword target and gap.
        page_split (SeoLinkPlanMonthPageSplit):
        anchor_plan (SeoLinkPlanMonthAnchorPlan):
        built_at (datetime.datetime):
        sourcing (int): Bought links this month still waiting for a source site within budget; above 0 the panel says we
            are sourcing sites for this month (staff are alerted).
    """

    month: str
    budget: int
    cap: int
    reason: str
    referring_domains: int
    targets: SeoLinkPlanMonthTargets
    page_split: SeoLinkPlanMonthPageSplit
    anchor_plan: SeoLinkPlanMonthAnchorPlan
    built_at: datetime.datetime
    sourcing: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        month = self.month

        budget = self.budget

        cap = self.cap

        reason = self.reason

        referring_domains = self.referring_domains

        targets = self.targets.to_dict()

        page_split = self.page_split.to_dict()

        anchor_plan = self.anchor_plan.to_dict()

        built_at = self.built_at.isoformat()

        sourcing = self.sourcing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "month": month,
                "budget": budget,
                "cap": cap,
                "reason": reason,
                "referring_domains": referring_domains,
                "targets": targets,
                "page_split": page_split,
                "anchor_plan": anchor_plan,
                "built_at": built_at,
                "sourcing": sourcing,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_link_plan_month_anchor_plan import SeoLinkPlanMonthAnchorPlan  # noqa: PLC0415
        from ..models.seo_link_plan_month_page_split import SeoLinkPlanMonthPageSplit  # noqa: PLC0415
        from ..models.seo_link_plan_month_targets import SeoLinkPlanMonthTargets  # noqa: PLC0415

        d = dict(src_dict)
        month = d.pop("month")

        budget = d.pop("budget")

        cap = d.pop("cap")

        reason = d.pop("reason")

        referring_domains = d.pop("referring_domains")

        targets = SeoLinkPlanMonthTargets.from_dict(d.pop("targets"))

        page_split = SeoLinkPlanMonthPageSplit.from_dict(d.pop("page_split"))

        anchor_plan = SeoLinkPlanMonthAnchorPlan.from_dict(d.pop("anchor_plan"))

        built_at = datetime.datetime.fromisoformat(d.pop("built_at"))

        sourcing = d.pop("sourcing")

        seo_link_plan_month = cls(
            month=month,
            budget=budget,
            cap=cap,
            reason=reason,
            referring_domains=referring_domains,
            targets=targets,
            page_split=page_split,
            anchor_plan=anchor_plan,
            built_at=built_at,
            sourcing=sourcing,
        )

        seo_link_plan_month.additional_properties = d
        return seo_link_plan_month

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
