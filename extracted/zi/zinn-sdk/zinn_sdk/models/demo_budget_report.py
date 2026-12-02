from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.demo_budget_report_demo import DemoBudgetReportDemo
from ..models.demo_budget_report_limit import DemoBudgetReportLimit
from ..types import UNSET, Unset

T = TypeVar("T", bound="DemoBudgetReport")


@_attrs_define
class DemoBudgetReport:
    """
    Attributes:
        demo (DemoBudgetReportDemo): Which hands-on demo: `tranzly` (demo.tranzly.io), `chat` (demo.zinnchat.com), `pbs`
            (demo.pagebuildersandwich.com) or `seo` (demo.zinnseo.com). Visitors spend no AI on `pbs` and `seo`, so those
            two report the `ops_*` limits only.
        limit (DemoBudgetReportLimit): Which budget ran out. Not every demo has every limit (a pair the platform does
            not know answers `422`): `day_count`, `day_usd` and `day_calls` are the visitors' daily budgets on `tranzly` and
            `chat`; `month_usd` is the plugin's own monthly spending cap on those two; `month_requests` and
            `visitor_month_usd` are the chat demo's only; `ops_day_usd` and `ops_day_calls` are the site's own background
            work (translation, indexing, scheduled jobs) on every demo and never stop a visitor.
        period (str): `YYYY-MM-DD` for a `day_*` limit, `YYYY-MM` for a `month_*` limit (UTC).
        spent (float):
        cap (float):
        count (int | Unset): Visitor actions today, for the e-mail.
    """

    demo: DemoBudgetReportDemo
    limit: DemoBudgetReportLimit
    period: str
    spent: float
    cap: float
    count: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        demo = self.demo.value

        limit = self.limit.value

        period = self.period

        spent = self.spent

        cap = self.cap

        count = self.count

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "demo": demo,
                "limit": limit,
                "period": period,
                "spent": spent,
                "cap": cap,
            }
        )
        if count is not UNSET:
            field_dict["count"] = count

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        demo = DemoBudgetReportDemo(d.pop("demo"))

        limit = DemoBudgetReportLimit(d.pop("limit"))

        period = d.pop("period")

        spent = d.pop("spent")

        cap = d.pop("cap")

        count = d.pop("count", UNSET)

        demo_budget_report = cls(
            demo=demo,
            limit=limit,
            period=period,
            spent=spent,
            cap=cap,
            count=count,
        )

        demo_budget_report.additional_properties = d
        return demo_budget_report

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
