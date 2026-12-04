from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteVisitUsage")


@_attrs_define
class SiteVisitUsage:
    """One site's metered visits for the current billing period, with the organisation-wide totals they count against. The
    allowance belongs to the plan and is shared across every site it pays for, so the site figure is reported with its
    denominator — 40,000 views is unremarkable on Agency Growth and a chargeable overage on Starter.

        Attributes:
            period_start (datetime.datetime):
            period_end (datetime.datetime):
            page_views (int): This site's billable human page views this period.
            excluded_page_views (int): This site's page views excluded as automated.
            org_page_views (int): Billable page views across every site on the plan.
            org_allowance (int): The plan's allowance for this period. `-1` means unlimited.
            org_unlimited (bool):
            org_metered (bool): Whether the plan meters page views at all (see `VisitUsage.metered`). False means no
                allowance applies, so `org_over_limit` is always false.
            org_over_limit (bool): Whether the plan's allowance is exceeded. The site keeps serving either way.
    """

    period_start: datetime.datetime
    period_end: datetime.datetime
    page_views: int
    excluded_page_views: int
    org_page_views: int
    org_allowance: int
    org_unlimited: bool
    org_metered: bool
    org_over_limit: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        page_views = self.page_views

        excluded_page_views = self.excluded_page_views

        org_page_views = self.org_page_views

        org_allowance = self.org_allowance

        org_unlimited = self.org_unlimited

        org_metered = self.org_metered

        org_over_limit = self.org_over_limit

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period_start": period_start,
                "period_end": period_end,
                "page_views": page_views,
                "excluded_page_views": excluded_page_views,
                "org_page_views": org_page_views,
                "org_allowance": org_allowance,
                "org_unlimited": org_unlimited,
                "org_metered": org_metered,
                "org_over_limit": org_over_limit,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        period_start = datetime.datetime.fromisoformat(d.pop("period_start"))

        period_end = datetime.datetime.fromisoformat(d.pop("period_end"))

        page_views = d.pop("page_views")

        excluded_page_views = d.pop("excluded_page_views")

        org_page_views = d.pop("org_page_views")

        org_allowance = d.pop("org_allowance")

        org_unlimited = d.pop("org_unlimited")

        org_metered = d.pop("org_metered")

        org_over_limit = d.pop("org_over_limit")

        site_visit_usage = cls(
            period_start=period_start,
            period_end=period_end,
            page_views=page_views,
            excluded_page_views=excluded_page_views,
            org_page_views=org_page_views,
            org_allowance=org_allowance,
            org_unlimited=org_unlimited,
            org_metered=org_metered,
            org_over_limit=org_over_limit,
        )

        site_visit_usage.additional_properties = d
        return site_visit_usage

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
