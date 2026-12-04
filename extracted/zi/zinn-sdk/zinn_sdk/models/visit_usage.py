from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="VisitUsage")


@_attrs_define
class VisitUsage:
    """An organisation's metered visits for one billing period, and the overage they have accrued. `page_views` is the
    **billable** number: human page views with bots, assets, redirects and errors excluded on the worker box, which is
    the only place the user-agent still exists.

    This is deliberately **not** the `visits` field on `SiteMetrics`. That one is distinct client IPs per day, and a
    month of daily distinct-IP counts double-counts every returning visitor — it is not a count of anything real and an
    invoice must never be derived from it. Page views are additive across days, which is precisely why they are what is
    billed.

        Attributes:
            period_start (datetime.datetime): Start of the subscription's current billing period.
            period_end (datetime.datetime): End of the subscription's current billing period.
            page_views (int): Billable human page views this period, across every site the plan pays for.
            excluded_page_views (int): Page views excluded as automated. Published so the bot rule is auditable — a customer
                disputing an invoice can see what they were not charged for.
            allowance (int): The ceiling applied to this period, already pro-rated where `prorated` is true. `-1` means
                unlimited.
            full_allowance (int): The plan's unscaled monthly `monthly_visits` grant, so the UI can quote the pricing-page
                figure alongside a pro-rated one.
            prorated (bool): Whether `allowance` was scaled down because this period began before metering did. Surfaced so
                a number that will not match the pricing page can be explained rather than looking like a shrunken plan.
            unlimited (bool): Whether the plan grants unlimited visits.
            metered (bool): Whether anything meters these page views (P2-114). False when no plan in the organisation's
                chain grants hosting, or the plan states no visit allowance: page views are still counted and shown, but
                `allowance` is 0 only because there is no number, so `remaining` and `over_by` are 0 and `over_limit` is false.
                A client shows "your plan does not limit page views", never an overage. Unlimited plans are metered (they state
                `-1`).
            remaining (int): Page views left in the allowance. Never negative.
            over_by (int): Page views beyond the allowance. Never negative.
            over_limit (bool): Whether the allowance has been exceeded. The site keeps serving either way.
            overage_blocks (int): Blocks of overage, rounded **up** — one page view over the allowance buys a whole block.
                Always `0` while page views are not billed in arrears (P1-124).
            overage_amount_minor (int | None): The overage charge in minor units of `overage_currency` (integer minor units,
                never a float). `null` when no overage rate is in force, which is not the same as zero. Always `null` while page
                views are not billed in arrears (P1-124, owner answers A194 and A288).
            overage_currency (None | str): ISO 4217 code for `overage_amount_minor`. Null exactly when it is.
    """

    period_start: datetime.datetime
    period_end: datetime.datetime
    page_views: int
    excluded_page_views: int
    allowance: int
    full_allowance: int
    prorated: bool
    unlimited: bool
    metered: bool
    remaining: int
    over_by: int
    over_limit: bool
    overage_blocks: int
    overage_amount_minor: int | None
    overage_currency: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        period_start = self.period_start.isoformat()

        period_end = self.period_end.isoformat()

        page_views = self.page_views

        excluded_page_views = self.excluded_page_views

        allowance = self.allowance

        full_allowance = self.full_allowance

        prorated = self.prorated

        unlimited = self.unlimited

        metered = self.metered

        remaining = self.remaining

        over_by = self.over_by

        over_limit = self.over_limit

        overage_blocks = self.overage_blocks

        overage_amount_minor: int | None
        overage_amount_minor = self.overage_amount_minor

        overage_currency: None | str
        overage_currency = self.overage_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "period_start": period_start,
                "period_end": period_end,
                "page_views": page_views,
                "excluded_page_views": excluded_page_views,
                "allowance": allowance,
                "full_allowance": full_allowance,
                "prorated": prorated,
                "unlimited": unlimited,
                "metered": metered,
                "remaining": remaining,
                "over_by": over_by,
                "over_limit": over_limit,
                "overage_blocks": overage_blocks,
                "overage_amount_minor": overage_amount_minor,
                "overage_currency": overage_currency,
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

        allowance = d.pop("allowance")

        full_allowance = d.pop("full_allowance")

        prorated = d.pop("prorated")

        unlimited = d.pop("unlimited")

        metered = d.pop("metered")

        remaining = d.pop("remaining")

        over_by = d.pop("over_by")

        over_limit = d.pop("over_limit")

        overage_blocks = d.pop("overage_blocks")

        def _parse_overage_amount_minor(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        overage_amount_minor = _parse_overage_amount_minor(d.pop("overage_amount_minor"))

        def _parse_overage_currency(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        overage_currency = _parse_overage_currency(d.pop("overage_currency"))

        visit_usage = cls(
            period_start=period_start,
            period_end=period_end,
            page_views=page_views,
            excluded_page_views=excluded_page_views,
            allowance=allowance,
            full_allowance=full_allowance,
            prorated=prorated,
            unlimited=unlimited,
            metered=metered,
            remaining=remaining,
            over_by=over_by,
            over_limit=over_limit,
            overage_blocks=overage_blocks,
            overage_amount_minor=overage_amount_minor,
            overage_currency=overage_currency,
        )

        visit_usage.additional_properties = d
        return visit_usage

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
