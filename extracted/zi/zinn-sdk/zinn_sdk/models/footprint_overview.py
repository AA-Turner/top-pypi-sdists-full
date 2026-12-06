from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.footprint_overview_checkable_sites_item import FootprintOverviewCheckableSitesItem
    from ..models.footprint_overview_managed_footprints import FootprintOverviewManagedFootprints
    from ..models.footprint_overview_trend_item import FootprintOverviewTrendItem
    from ..models.footprint_run_summary import FootprintRunSummary
    from ..models.footprint_site import FootprintSite


T = TypeVar("T", bound="FootprintOverview")


@_attrs_define
class FootprintOverview:
    """
    Attributes:
        enabled (bool):
        managed_footprints (FootprintOverviewManagedFootprints): The footprints the Footprint-Free line manages
            automatically: `sold` is the `managed_footprints` entitlement the account's plans grant (0 when none does),
            `measured` is how many the platform's code measurably manages, by `groups` (`wordpress` stripped by Zinn®
            Footprint, `crawler` SEO crawler families shut out, `edge` per-site placements, `watched` cross-site signals the
            checker reads).
        cadence_days (int): How often every site is checked automatically; 0 when off.
        external_allowance (int): Sites hosted elsewhere allowed; -1 is unlimited.
        external_used (int):
        checks_allowance (int): On-demand checks a month; -1 is unlimited.
        checks_used (int):
        hosted_count (int): Sites hosted with us — always included.
        checkable_sites (list[FootprintOverviewCheckableSitesItem]): Every site a check started now would cover — hosted
            with us or added as hosted elsewhere — in name order. The sites a `site` or `custom` check may name. Empty while
            the checker is not on the account.
        sites (list[FootprintSite]):
        trend (list[FootprintOverviewTrendItem]):
        external_remaining (int | None | Unset):
        checks_remaining (int | None | Unset):
        next_run_at (datetime.datetime | None | Unset): When the next automatic check starts. Never a past date: an
            account whose stored date has passed is due and reads now with `next_run_due` true (the hourly sweep starts it
            on its next fire). Null when the plan is off, or when the account is not in good standing (it resumes once
            reinstated).
        next_run_due (bool | Unset): The next automatic check is due now and starts within the hour.
        latest (FootprintRunSummary | None | Unset):
        running (FootprintRunSummary | None | Unset):
    """

    enabled: bool
    managed_footprints: FootprintOverviewManagedFootprints
    cadence_days: int
    external_allowance: int
    external_used: int
    checks_allowance: int
    checks_used: int
    hosted_count: int
    checkable_sites: list[FootprintOverviewCheckableSitesItem]
    sites: list[FootprintSite]
    trend: list[FootprintOverviewTrendItem]
    external_remaining: int | None | Unset = UNSET
    checks_remaining: int | None | Unset = UNSET
    next_run_at: datetime.datetime | None | Unset = UNSET
    next_run_due: bool | Unset = UNSET
    latest: FootprintRunSummary | None | Unset = UNSET
    running: FootprintRunSummary | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.footprint_run_summary import FootprintRunSummary  # noqa: PLC0415

        enabled = self.enabled

        managed_footprints = self.managed_footprints.to_dict()

        cadence_days = self.cadence_days

        external_allowance = self.external_allowance

        external_used = self.external_used

        checks_allowance = self.checks_allowance

        checks_used = self.checks_used

        hosted_count = self.hosted_count

        checkable_sites = []
        for checkable_sites_item_data in self.checkable_sites:
            checkable_sites_item = checkable_sites_item_data.to_dict()
            checkable_sites.append(checkable_sites_item)

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        trend = []
        for trend_item_data in self.trend:
            trend_item = trend_item_data.to_dict()
            trend.append(trend_item)

        external_remaining: int | None | Unset
        if isinstance(self.external_remaining, Unset):
            external_remaining = UNSET
        else:
            external_remaining = self.external_remaining

        checks_remaining: int | None | Unset
        if isinstance(self.checks_remaining, Unset):
            checks_remaining = UNSET
        else:
            checks_remaining = self.checks_remaining

        next_run_at: None | str | Unset
        if isinstance(self.next_run_at, Unset):
            next_run_at = UNSET
        elif isinstance(self.next_run_at, datetime.datetime):
            next_run_at = self.next_run_at.isoformat()
        else:
            next_run_at = self.next_run_at

        next_run_due = self.next_run_due

        latest: dict[str, Any] | None | Unset
        if isinstance(self.latest, Unset):
            latest = UNSET
        elif isinstance(self.latest, FootprintRunSummary):
            latest = self.latest.to_dict()
        else:
            latest = self.latest

        running: dict[str, Any] | None | Unset
        if isinstance(self.running, Unset):
            running = UNSET
        elif isinstance(self.running, FootprintRunSummary):
            running = self.running.to_dict()
        else:
            running = self.running

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "managed_footprints": managed_footprints,
                "cadence_days": cadence_days,
                "external_allowance": external_allowance,
                "external_used": external_used,
                "checks_allowance": checks_allowance,
                "checks_used": checks_used,
                "hosted_count": hosted_count,
                "checkable_sites": checkable_sites,
                "sites": sites,
                "trend": trend,
            }
        )
        if external_remaining is not UNSET:
            field_dict["external_remaining"] = external_remaining
        if checks_remaining is not UNSET:
            field_dict["checks_remaining"] = checks_remaining
        if next_run_at is not UNSET:
            field_dict["next_run_at"] = next_run_at
        if next_run_due is not UNSET:
            field_dict["next_run_due"] = next_run_due
        if latest is not UNSET:
            field_dict["latest"] = latest
        if running is not UNSET:
            field_dict["running"] = running

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.footprint_overview_checkable_sites_item import FootprintOverviewCheckableSitesItem  # noqa: PLC0415
        from ..models.footprint_overview_managed_footprints import FootprintOverviewManagedFootprints  # noqa: PLC0415
        from ..models.footprint_overview_trend_item import FootprintOverviewTrendItem  # noqa: PLC0415
        from ..models.footprint_run_summary import FootprintRunSummary  # noqa: PLC0415
        from ..models.footprint_site import FootprintSite  # noqa: PLC0415

        d = dict(src_dict)
        enabled = d.pop("enabled")

        managed_footprints = FootprintOverviewManagedFootprints.from_dict(d.pop("managed_footprints"))

        cadence_days = d.pop("cadence_days")

        external_allowance = d.pop("external_allowance")

        external_used = d.pop("external_used")

        checks_allowance = d.pop("checks_allowance")

        checks_used = d.pop("checks_used")

        hosted_count = d.pop("hosted_count")

        checkable_sites = []
        _checkable_sites = d.pop("checkable_sites")
        for checkable_sites_item_data in _checkable_sites:
            checkable_sites_item = FootprintOverviewCheckableSitesItem.from_dict(checkable_sites_item_data)

            checkable_sites.append(checkable_sites_item)

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = FootprintSite.from_dict(sites_item_data)

            sites.append(sites_item)

        trend = []
        _trend = d.pop("trend")
        for trend_item_data in _trend:
            trend_item = FootprintOverviewTrendItem.from_dict(trend_item_data)

            trend.append(trend_item)

        def _parse_external_remaining(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        external_remaining = _parse_external_remaining(d.pop("external_remaining", UNSET))

        def _parse_checks_remaining(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        checks_remaining = _parse_checks_remaining(d.pop("checks_remaining", UNSET))

        def _parse_next_run_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_run_at_type_0 = datetime.datetime.fromisoformat(data)

                return next_run_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        next_run_at = _parse_next_run_at(d.pop("next_run_at", UNSET))

        next_run_due = d.pop("next_run_due", UNSET)

        def _parse_latest(data: object) -> FootprintRunSummary | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                latest_type_1 = FootprintRunSummary.from_dict(data)

                return latest_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(FootprintRunSummary | None | Unset, data)

        latest = _parse_latest(d.pop("latest", UNSET))

        def _parse_running(data: object) -> FootprintRunSummary | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                running_type_1 = FootprintRunSummary.from_dict(data)

                return running_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(FootprintRunSummary | None | Unset, data)

        running = _parse_running(d.pop("running", UNSET))

        footprint_overview = cls(
            enabled=enabled,
            managed_footprints=managed_footprints,
            cadence_days=cadence_days,
            external_allowance=external_allowance,
            external_used=external_used,
            checks_allowance=checks_allowance,
            checks_used=checks_used,
            hosted_count=hosted_count,
            checkable_sites=checkable_sites,
            sites=sites,
            trend=trend,
            external_remaining=external_remaining,
            checks_remaining=checks_remaining,
            next_run_at=next_run_at,
            next_run_due=next_run_due,
            latest=latest,
            running=running,
        )

        footprint_overview.additional_properties = d
        return footprint_overview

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
