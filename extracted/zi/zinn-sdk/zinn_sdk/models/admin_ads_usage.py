from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_ads_usage_project import AdminAdsUsageProject
    from ..models.admin_ads_usage_rows_item import AdminAdsUsageRowsItem
    from ..models.admin_ads_usage_top import AdminAdsUsageTop


T = TypeVar("T", bound="AdminAdsUsage")


@_attrs_define
class AdminAdsUsage:
    """
    Attributes:
        alert_ratio (float): The share of a project's budget that alerts.
        interactive_reserve_ratio (float): The share of a project's budget kept for customer-initiated requests (B11).
        projects (list[AdminAdsUsageProject]):
        top (list[AdminAdsUsageTop]): Today's ten busiest usage rows across every project (B11).
        rows (list[AdminAdsUsageRowsItem]):
    """

    alert_ratio: float
    interactive_reserve_ratio: float
    projects: list[AdminAdsUsageProject]
    top: list[AdminAdsUsageTop]
    rows: list[AdminAdsUsageRowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        alert_ratio = self.alert_ratio

        interactive_reserve_ratio = self.interactive_reserve_ratio

        projects = []
        for projects_item_data in self.projects:
            projects_item = projects_item_data.to_dict()
            projects.append(projects_item)

        top = []
        for top_item_data in self.top:
            top_item = top_item_data.to_dict()
            top.append(top_item)

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "alert_ratio": alert_ratio,
                "interactive_reserve_ratio": interactive_reserve_ratio,
                "projects": projects,
                "top": top,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_ads_usage_project import AdminAdsUsageProject  # noqa: PLC0415
        from ..models.admin_ads_usage_rows_item import AdminAdsUsageRowsItem  # noqa: PLC0415
        from ..models.admin_ads_usage_top import AdminAdsUsageTop  # noqa: PLC0415

        d = dict(src_dict)
        alert_ratio = d.pop("alert_ratio")

        interactive_reserve_ratio = d.pop("interactive_reserve_ratio")

        projects = []
        _projects = d.pop("projects")
        for projects_item_data in _projects:
            projects_item = AdminAdsUsageProject.from_dict(projects_item_data)

            projects.append(projects_item)

        top = []
        _top = d.pop("top")
        for top_item_data in _top:
            top_item = AdminAdsUsageTop.from_dict(top_item_data)

            top.append(top_item)

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AdminAdsUsageRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        admin_ads_usage = cls(
            alert_ratio=alert_ratio,
            interactive_reserve_ratio=interactive_reserve_ratio,
            projects=projects,
            top=top,
            rows=rows,
        )

        admin_ads_usage.additional_properties = d
        return admin_ads_usage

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
