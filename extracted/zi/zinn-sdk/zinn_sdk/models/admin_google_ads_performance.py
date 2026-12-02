from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_google_ads_figures import AdminGoogleAdsFigures
    from ..models.admin_google_ads_figures_page import AdminGoogleAdsFiguresPage
    from ..models.admin_google_ads_finding import AdminGoogleAdsFinding
    from ..models.admin_google_ads_performance_counts import AdminGoogleAdsPerformanceCounts
    from ..models.admin_google_ads_performance_owner_decisions_item import AdminGoogleAdsPerformanceOwnerDecisionsItem
    from ..models.admin_google_ads_performance_runs_item import AdminGoogleAdsPerformanceRunsItem
    from ..models.admin_google_ads_performance_settings import AdminGoogleAdsPerformanceSettings
    from ..models.admin_google_ads_performance_tests_item import AdminGoogleAdsPerformanceTestsItem


T = TypeVar("T", bound="AdminGoogleAdsPerformance")


@_attrs_define
class AdminGoogleAdsPerformance:
    """
    Attributes:
        connected (bool):
        days (int):
        currency (str):
        totals (AdminGoogleAdsFigures): One row of advertising figures. Cost and conversion value are integer micros of
            the account currency (1,000,000 = one unit); conversions are thousandths.
        by_campaign (list[AdminGoogleAdsFigures]):
        by_product (list[AdminGoogleAdsFigures]):
        by_country (AdminGoogleAdsFiguresPage):
        search_terms (AdminGoogleAdsFiguresPage):
        keywords (AdminGoogleAdsFiguresPage):
        needs_you (list[AdminGoogleAdsFinding]): The only things the owner decides (at most 50).
        autopilot (list[AdminGoogleAdsFinding]): What the audit changed by itself in the last 14 days, newest first —
            every one of them, each with its Undo (the e-mail links ?undo=<id> to any of them).
        information (list[AdminGoogleAdsFinding]): Facts with no decision — pacing, tracking, warnings, not-showing
            reasons (at most 50).
        counts (AdminGoogleAdsPerformanceCounts):
        tests (list[AdminGoogleAdsPerformanceTestsItem]): Push tests the autopilot knows about (owner ruling
            2026-10-13), newest first — every running or extended test, plus the ten most recent finished ones.
        changes (list[AdminGoogleAdsFinding]): Decisions people made (apply, dismiss), newest first.
        runs (list[AdminGoogleAdsPerformanceRunsItem]):
        settings (AdminGoogleAdsPerformanceSettings):
        owner_can_approve (bool): HOUSE-OWNER-CLICK (owner answer 2026-11-08): true only when the caller is the platform
            owner (`ZINN_PLATFORM_OWNER_USER_ID`) signed in interactively on the admin console client (not an API key, an
            MCP token, an impersonation session or another client's token). Only his own Apply / Dismiss sends a change to
            the house account, exactly one change per click; the console shows the Approve button to him alone. True even
            when his sign-in is not fresh: the click then answers 403 `STEP_UP_REQUIRED` and he signs in again with his
            second factor.
        customer_id (str | Unset):
        owner_decisions (list[AdminGoogleAdsPerformanceOwnerDecisionsItem] | Unset): The owner's own budgets (L72,
            docs/1003 §9.4d), newest first, at most 20. While one is `active` or `awaiting` no autopilot step changes that
            campaign's budget (ceiling trim, auto-scale, shift, re-balances, a push test's steering or end-of-test revert).
            A dated `test` does not drop by itself; on its end date it becomes `awaiting` with a verdict and stays until the
            owner answers.
        owner_click_checking (list[str] | Unset): HOUSE-OWNER-CLICK FIX r5: ids of the findings whose owner click got no
            reply from Google (outcome unknown) and is not yet settled by a read of the account. The console shows staff a
            "still checking" note on each; the owner's click on one answers 409 `refusal.googleAds.outcomeChecking` and
            sends nothing, with no time limit, until a read (his next click or the house audit) settles it. Never re-sent on
            its own.
    """

    connected: bool
    days: int
    currency: str
    totals: AdminGoogleAdsFigures
    by_campaign: list[AdminGoogleAdsFigures]
    by_product: list[AdminGoogleAdsFigures]
    by_country: AdminGoogleAdsFiguresPage
    search_terms: AdminGoogleAdsFiguresPage
    keywords: AdminGoogleAdsFiguresPage
    needs_you: list[AdminGoogleAdsFinding]
    autopilot: list[AdminGoogleAdsFinding]
    information: list[AdminGoogleAdsFinding]
    counts: AdminGoogleAdsPerformanceCounts
    tests: list[AdminGoogleAdsPerformanceTestsItem]
    changes: list[AdminGoogleAdsFinding]
    runs: list[AdminGoogleAdsPerformanceRunsItem]
    settings: AdminGoogleAdsPerformanceSettings
    owner_can_approve: bool
    customer_id: str | Unset = UNSET
    owner_decisions: list[AdminGoogleAdsPerformanceOwnerDecisionsItem] | Unset = UNSET
    owner_click_checking: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connected = self.connected

        days = self.days

        currency = self.currency

        totals = self.totals.to_dict()

        by_campaign = []
        for by_campaign_item_data in self.by_campaign:
            by_campaign_item = by_campaign_item_data.to_dict()
            by_campaign.append(by_campaign_item)

        by_product = []
        for by_product_item_data in self.by_product:
            by_product_item = by_product_item_data.to_dict()
            by_product.append(by_product_item)

        by_country = self.by_country.to_dict()

        search_terms = self.search_terms.to_dict()

        keywords = self.keywords.to_dict()

        needs_you = []
        for needs_you_item_data in self.needs_you:
            needs_you_item = needs_you_item_data.to_dict()
            needs_you.append(needs_you_item)

        autopilot = []
        for autopilot_item_data in self.autopilot:
            autopilot_item = autopilot_item_data.to_dict()
            autopilot.append(autopilot_item)

        information = []
        for information_item_data in self.information:
            information_item = information_item_data.to_dict()
            information.append(information_item)

        counts = self.counts.to_dict()

        tests = []
        for tests_item_data in self.tests:
            tests_item = tests_item_data.to_dict()
            tests.append(tests_item)

        changes = []
        for changes_item_data in self.changes:
            changes_item = changes_item_data.to_dict()
            changes.append(changes_item)

        runs = []
        for runs_item_data in self.runs:
            runs_item = runs_item_data.to_dict()
            runs.append(runs_item)

        settings = self.settings.to_dict()

        owner_can_approve = self.owner_can_approve

        customer_id = self.customer_id

        owner_decisions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.owner_decisions, Unset):
            owner_decisions = []
            for owner_decisions_item_data in self.owner_decisions:
                owner_decisions_item = owner_decisions_item_data.to_dict()
                owner_decisions.append(owner_decisions_item)

        owner_click_checking: list[str] | Unset = UNSET
        if not isinstance(self.owner_click_checking, Unset):
            owner_click_checking = self.owner_click_checking

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connected": connected,
                "days": days,
                "currency": currency,
                "totals": totals,
                "by_campaign": by_campaign,
                "by_product": by_product,
                "by_country": by_country,
                "search_terms": search_terms,
                "keywords": keywords,
                "needs_you": needs_you,
                "autopilot": autopilot,
                "information": information,
                "counts": counts,
                "tests": tests,
                "changes": changes,
                "runs": runs,
                "settings": settings,
                "owner_can_approve": owner_can_approve,
            }
        )
        if customer_id is not UNSET:
            field_dict["customer_id"] = customer_id
        if owner_decisions is not UNSET:
            field_dict["owner_decisions"] = owner_decisions
        if owner_click_checking is not UNSET:
            field_dict["owner_click_checking"] = owner_click_checking

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_google_ads_figures import AdminGoogleAdsFigures  # noqa: PLC0415
        from ..models.admin_google_ads_figures_page import AdminGoogleAdsFiguresPage  # noqa: PLC0415
        from ..models.admin_google_ads_finding import AdminGoogleAdsFinding  # noqa: PLC0415
        from ..models.admin_google_ads_performance_counts import AdminGoogleAdsPerformanceCounts  # noqa: PLC0415
        from ..models.admin_google_ads_performance_owner_decisions_item import (
            AdminGoogleAdsPerformanceOwnerDecisionsItem,  # noqa: PLC0415
        )
        from ..models.admin_google_ads_performance_runs_item import AdminGoogleAdsPerformanceRunsItem  # noqa: PLC0415
        from ..models.admin_google_ads_performance_settings import AdminGoogleAdsPerformanceSettings  # noqa: PLC0415
        from ..models.admin_google_ads_performance_tests_item import AdminGoogleAdsPerformanceTestsItem  # noqa: PLC0415

        d = dict(src_dict)
        connected = d.pop("connected")

        days = d.pop("days")

        currency = d.pop("currency")

        totals = AdminGoogleAdsFigures.from_dict(d.pop("totals"))

        by_campaign = []
        _by_campaign = d.pop("by_campaign")
        for by_campaign_item_data in _by_campaign:
            by_campaign_item = AdminGoogleAdsFigures.from_dict(by_campaign_item_data)

            by_campaign.append(by_campaign_item)

        by_product = []
        _by_product = d.pop("by_product")
        for by_product_item_data in _by_product:
            by_product_item = AdminGoogleAdsFigures.from_dict(by_product_item_data)

            by_product.append(by_product_item)

        by_country = AdminGoogleAdsFiguresPage.from_dict(d.pop("by_country"))

        search_terms = AdminGoogleAdsFiguresPage.from_dict(d.pop("search_terms"))

        keywords = AdminGoogleAdsFiguresPage.from_dict(d.pop("keywords"))

        needs_you = []
        _needs_you = d.pop("needs_you")
        for needs_you_item_data in _needs_you:
            needs_you_item = AdminGoogleAdsFinding.from_dict(needs_you_item_data)

            needs_you.append(needs_you_item)

        autopilot = []
        _autopilot = d.pop("autopilot")
        for autopilot_item_data in _autopilot:
            autopilot_item = AdminGoogleAdsFinding.from_dict(autopilot_item_data)

            autopilot.append(autopilot_item)

        information = []
        _information = d.pop("information")
        for information_item_data in _information:
            information_item = AdminGoogleAdsFinding.from_dict(information_item_data)

            information.append(information_item)

        counts = AdminGoogleAdsPerformanceCounts.from_dict(d.pop("counts"))

        tests = []
        _tests = d.pop("tests")
        for tests_item_data in _tests:
            tests_item = AdminGoogleAdsPerformanceTestsItem.from_dict(tests_item_data)

            tests.append(tests_item)

        changes = []
        _changes = d.pop("changes")
        for changes_item_data in _changes:
            changes_item = AdminGoogleAdsFinding.from_dict(changes_item_data)

            changes.append(changes_item)

        runs = []
        _runs = d.pop("runs")
        for runs_item_data in _runs:
            runs_item = AdminGoogleAdsPerformanceRunsItem.from_dict(runs_item_data)

            runs.append(runs_item)

        settings = AdminGoogleAdsPerformanceSettings.from_dict(d.pop("settings"))

        owner_can_approve = d.pop("owner_can_approve")

        customer_id = d.pop("customer_id", UNSET)

        _owner_decisions = d.pop("owner_decisions", UNSET)
        owner_decisions: list[AdminGoogleAdsPerformanceOwnerDecisionsItem] | Unset = UNSET
        if _owner_decisions is not UNSET:
            owner_decisions = []
            for owner_decisions_item_data in _owner_decisions:
                owner_decisions_item = AdminGoogleAdsPerformanceOwnerDecisionsItem.from_dict(owner_decisions_item_data)

                owner_decisions.append(owner_decisions_item)

        owner_click_checking = cast(list[str], d.pop("owner_click_checking", UNSET))

        admin_google_ads_performance = cls(
            connected=connected,
            days=days,
            currency=currency,
            totals=totals,
            by_campaign=by_campaign,
            by_product=by_product,
            by_country=by_country,
            search_terms=search_terms,
            keywords=keywords,
            needs_you=needs_you,
            autopilot=autopilot,
            information=information,
            counts=counts,
            tests=tests,
            changes=changes,
            runs=runs,
            settings=settings,
            owner_can_approve=owner_can_approve,
            customer_id=customer_id,
            owner_decisions=owner_decisions,
            owner_click_checking=owner_click_checking,
        )

        admin_google_ads_performance.additional_properties = d
        return admin_google_ads_performance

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
