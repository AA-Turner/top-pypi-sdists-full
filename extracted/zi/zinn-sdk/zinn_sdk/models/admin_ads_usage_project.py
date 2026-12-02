from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_ads_usage_day import AdminAdsUsageDay
    from ..models.admin_ads_usage_project_today import AdminAdsUsageProjectToday


T = TypeVar("T", bound="AdminAdsUsageProject")


@_attrs_define
class AdminAdsUsageProject:
    """
    Attributes:
        number (str): The Google Cloud project number.
        name (str): The Google Cloud project id.
        role (str): `house` (our own ad account) or `customers`.
        access_level (str): The project's Google Ads API access level.
        daily_cap (int): The project's daily operation cap.
        budget (int): V2's share of it — the project's bucket.
        background_limit (int): Where scheduled (background) work stops and defers to the reset; the rest of the bucket
            is kept for customer-initiated requests (B11).
        today (AdminAdsUsageProjectToday):
        used_ratio (float): Today's operations / budget.
        days (list[AdminAdsUsageDay]):
    """

    number: str
    name: str
    role: str
    access_level: str
    daily_cap: int
    budget: int
    background_limit: int
    today: AdminAdsUsageProjectToday
    used_ratio: float
    days: list[AdminAdsUsageDay]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        number = self.number

        name = self.name

        role = self.role

        access_level = self.access_level

        daily_cap = self.daily_cap

        budget = self.budget

        background_limit = self.background_limit

        today = self.today.to_dict()

        used_ratio = self.used_ratio

        days = []
        for days_item_data in self.days:
            days_item = days_item_data.to_dict()
            days.append(days_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "number": number,
                "name": name,
                "role": role,
                "access_level": access_level,
                "daily_cap": daily_cap,
                "budget": budget,
                "background_limit": background_limit,
                "today": today,
                "used_ratio": used_ratio,
                "days": days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ads_usage_day import AdminAdsUsageDay  # noqa: PLC0415
        from ..models.admin_ads_usage_project_today import AdminAdsUsageProjectToday  # noqa: PLC0415

        d = dict(src_dict)
        number = d.pop("number")

        name = d.pop("name")

        role = d.pop("role")

        access_level = d.pop("access_level")

        daily_cap = d.pop("daily_cap")

        budget = d.pop("budget")

        background_limit = d.pop("background_limit")

        today = AdminAdsUsageProjectToday.from_dict(d.pop("today"))

        used_ratio = d.pop("used_ratio")

        days = []
        _days = d.pop("days")
        for days_item_data in _days:
            days_item = AdminAdsUsageDay.from_dict(days_item_data)

            days.append(days_item)

        admin_ads_usage_project = cls(
            number=number,
            name=name,
            role=role,
            access_level=access_level,
            daily_cap=daily_cap,
            budget=budget,
            background_limit=background_limit,
            today=today,
            used_ratio=used_ratio,
            days=days,
        )

        admin_ads_usage_project.additional_properties = d
        return admin_ads_usage_project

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
