from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.moz_vendor_usage_advice import MozVendorUsageAdvice
    from ..models.moz_vendor_usage_daily_item import MozVendorUsageDailyItem
    from ..models.moz_vendor_usage_plans_item import MozVendorUsagePlansItem
    from ..models.moz_vendor_usage_projects_item import MozVendorUsageProjectsItem


T = TypeVar("T", bound="MozVendorUsage")


@_attrs_define
class MozVendorUsage:
    """The shared Moz account, as `getMozVendorUsage` reports it (s1014 MOZ-V2).

    Attributes:
        read_at (datetime.datetime | None):
        read_ok (bool):
        allotted (int | None):  Example: 120000.
        used (int | None):  Example: 4120.
        daily (list[MozVendorUsageDailyItem]):
        projected_month_end (int | None):
        projects (list[MozVendorUsageProjectsItem]):
        advice (MozVendorUsageAdvice):
        plans (list[MozVendorUsagePlansItem]):
        read_error (str | Unset):
        accepted_monthly_rows (int | Unset): The owner-set ACCEPTED monthly ceiling (owner 2026-11-05: 200,000; overage
            up to it is paid on purpose). The overage alert fires only when `projected_month_end` passes it. Not Moz's
            `allotted`, which stays as reported. Example: 200000.
        projected_overage_rows (int | None | Unset): Projected rows past `allotted` this period (0 when under; null = no
            projection yet). Example: 50251.
        projected_overage_cost_minor (int | None | Unset): The projected overage charge on the current plan in integer
            minor units of `advice.currency` (the plan cost at the projection minus its monthly price). Example: 12000.
        period_reset_at (datetime.datetime | None | Unset):
        today_rows (int | Unset):
        daily_burn_avg_7d (float | Unset):
        spare_rows (int | None | Unset):
    """

    read_at: datetime.datetime | None
    read_ok: bool
    allotted: int | None
    used: int | None
    daily: list[MozVendorUsageDailyItem]
    projected_month_end: int | None
    projects: list[MozVendorUsageProjectsItem]
    advice: MozVendorUsageAdvice
    plans: list[MozVendorUsagePlansItem]
    read_error: str | Unset = UNSET
    accepted_monthly_rows: int | Unset = UNSET
    projected_overage_rows: int | None | Unset = UNSET
    projected_overage_cost_minor: int | None | Unset = UNSET
    period_reset_at: datetime.datetime | None | Unset = UNSET
    today_rows: int | Unset = UNSET
    daily_burn_avg_7d: float | Unset = UNSET
    spare_rows: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        read_at: None | str
        if isinstance(self.read_at, datetime.datetime):
            read_at = self.read_at.isoformat()
        else:
            read_at = self.read_at

        read_ok = self.read_ok

        allotted: int | None
        allotted = self.allotted

        used: int | None
        used = self.used

        daily = []
        for daily_item_data in self.daily:
            daily_item = daily_item_data.to_dict()
            daily.append(daily_item)

        projected_month_end: int | None
        projected_month_end = self.projected_month_end

        projects = []
        for projects_item_data in self.projects:
            projects_item = projects_item_data.to_dict()
            projects.append(projects_item)

        advice = self.advice.to_dict()

        plans = []
        for plans_item_data in self.plans:
            plans_item = plans_item_data.to_dict()
            plans.append(plans_item)

        read_error = self.read_error

        accepted_monthly_rows = self.accepted_monthly_rows

        projected_overage_rows: int | None | Unset
        if isinstance(self.projected_overage_rows, Unset):
            projected_overage_rows = UNSET
        else:
            projected_overage_rows = self.projected_overage_rows

        projected_overage_cost_minor: int | None | Unset
        if isinstance(self.projected_overage_cost_minor, Unset):
            projected_overage_cost_minor = UNSET
        else:
            projected_overage_cost_minor = self.projected_overage_cost_minor

        period_reset_at: None | str | Unset
        if isinstance(self.period_reset_at, Unset):
            period_reset_at = UNSET
        elif isinstance(self.period_reset_at, datetime.datetime):
            period_reset_at = self.period_reset_at.isoformat()
        else:
            period_reset_at = self.period_reset_at

        today_rows = self.today_rows

        daily_burn_avg_7d = self.daily_burn_avg_7d

        spare_rows: int | None | Unset
        if isinstance(self.spare_rows, Unset):
            spare_rows = UNSET
        else:
            spare_rows = self.spare_rows

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "read_at": read_at,
                "read_ok": read_ok,
                "allotted": allotted,
                "used": used,
                "daily": daily,
                "projected_month_end": projected_month_end,
                "projects": projects,
                "advice": advice,
                "plans": plans,
            }
        )
        if read_error is not UNSET:
            field_dict["read_error"] = read_error
        if accepted_monthly_rows is not UNSET:
            field_dict["accepted_monthly_rows"] = accepted_monthly_rows
        if projected_overage_rows is not UNSET:
            field_dict["projected_overage_rows"] = projected_overage_rows
        if projected_overage_cost_minor is not UNSET:
            field_dict["projected_overage_cost_minor"] = projected_overage_cost_minor
        if period_reset_at is not UNSET:
            field_dict["period_reset_at"] = period_reset_at
        if today_rows is not UNSET:
            field_dict["today_rows"] = today_rows
        if daily_burn_avg_7d is not UNSET:
            field_dict["daily_burn_avg_7d"] = daily_burn_avg_7d
        if spare_rows is not UNSET:
            field_dict["spare_rows"] = spare_rows

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.moz_vendor_usage_advice import MozVendorUsageAdvice  # noqa: PLC0415
        from ..models.moz_vendor_usage_daily_item import MozVendorUsageDailyItem  # noqa: PLC0415
        from ..models.moz_vendor_usage_plans_item import MozVendorUsagePlansItem  # noqa: PLC0415
        from ..models.moz_vendor_usage_projects_item import MozVendorUsageProjectsItem  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_read_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                read_at_type_0 = datetime.datetime.fromisoformat(data)

                return read_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        read_at = _parse_read_at(d.pop("read_at"))

        read_ok = d.pop("read_ok")

        def _parse_allotted(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        allotted = _parse_allotted(d.pop("allotted"))

        def _parse_used(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used = _parse_used(d.pop("used"))

        daily = []
        _daily = d.pop("daily")
        for daily_item_data in _daily:
            daily_item = MozVendorUsageDailyItem.from_dict(daily_item_data)

            daily.append(daily_item)

        def _parse_projected_month_end(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        projected_month_end = _parse_projected_month_end(d.pop("projected_month_end"))

        projects = []
        _projects = d.pop("projects")
        for projects_item_data in _projects:
            projects_item = MozVendorUsageProjectsItem.from_dict(projects_item_data)

            projects.append(projects_item)

        advice = MozVendorUsageAdvice.from_dict(d.pop("advice"))

        plans = []
        _plans = d.pop("plans")
        for plans_item_data in _plans:
            plans_item = MozVendorUsagePlansItem.from_dict(plans_item_data)

            plans.append(plans_item)

        read_error = d.pop("read_error", UNSET)

        accepted_monthly_rows = d.pop("accepted_monthly_rows", UNSET)

        def _parse_projected_overage_rows(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        projected_overage_rows = _parse_projected_overage_rows(d.pop("projected_overage_rows", UNSET))

        def _parse_projected_overage_cost_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        projected_overage_cost_minor = _parse_projected_overage_cost_minor(d.pop("projected_overage_cost_minor", UNSET))

        def _parse_period_reset_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                period_reset_at_type_0 = datetime.datetime.fromisoformat(data)

                return period_reset_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        period_reset_at = _parse_period_reset_at(d.pop("period_reset_at", UNSET))

        today_rows = d.pop("today_rows", UNSET)

        daily_burn_avg_7d = d.pop("daily_burn_avg_7d", UNSET)

        def _parse_spare_rows(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        spare_rows = _parse_spare_rows(d.pop("spare_rows", UNSET))

        moz_vendor_usage = cls(
            read_at=read_at,
            read_ok=read_ok,
            allotted=allotted,
            used=used,
            daily=daily,
            projected_month_end=projected_month_end,
            projects=projects,
            advice=advice,
            plans=plans,
            read_error=read_error,
            accepted_monthly_rows=accepted_monthly_rows,
            projected_overage_rows=projected_overage_rows,
            projected_overage_cost_minor=projected_overage_cost_minor,
            period_reset_at=period_reset_at,
            today_rows=today_rows,
            daily_burn_avg_7d=daily_burn_avg_7d,
            spare_rows=spare_rows,
        )

        moz_vendor_usage.additional_properties = d
        return moz_vendor_usage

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
