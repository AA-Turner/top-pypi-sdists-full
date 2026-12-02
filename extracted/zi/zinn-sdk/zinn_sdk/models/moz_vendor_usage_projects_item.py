from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MozVendorUsageProjectsItem")


@_attrs_define
class MozVendorUsageProjectsItem:
    """
    Attributes:
        project (str):
        label (str):
        monthly_rows (int):
        alert_percent (int):
        used (int | None):
        percent (float | None):
    """

    project: str
    label: str
    monthly_rows: int
    alert_percent: int
    used: int | None
    percent: float | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        project = self.project

        label = self.label

        monthly_rows = self.monthly_rows

        alert_percent = self.alert_percent

        used: int | None
        used = self.used

        percent: float | None
        percent = self.percent

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "project": project,
                "label": label,
                "monthly_rows": monthly_rows,
                "alert_percent": alert_percent,
                "used": used,
                "percent": percent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        project = d.pop("project")

        label = d.pop("label")

        monthly_rows = d.pop("monthly_rows")

        alert_percent = d.pop("alert_percent")

        def _parse_used(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        used = _parse_used(d.pop("used"))

        def _parse_percent(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        percent = _parse_percent(d.pop("percent"))

        moz_vendor_usage_projects_item = cls(
            project=project,
            label=label,
            monthly_rows=monthly_rows,
            alert_percent=alert_percent,
            used=used,
            percent=percent,
        )

        moz_vendor_usage_projects_item.additional_properties = d
        return moz_vendor_usage_projects_item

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
