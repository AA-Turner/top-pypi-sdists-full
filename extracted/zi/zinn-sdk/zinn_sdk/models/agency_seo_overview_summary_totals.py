from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AgencySeoOverviewSummaryTotals")


@_attrs_define
class AgencySeoOverviewSummaryTotals:
    """
    Attributes:
        sites (int):
        active_sites (int):
        spent_this_month_micros (int):
        open_guard_incidents (int):
    """

    sites: int
    active_sites: int
    spent_this_month_micros: int
    open_guard_incidents: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sites = self.sites

        active_sites = self.active_sites

        spent_this_month_micros = self.spent_this_month_micros

        open_guard_incidents = self.open_guard_incidents

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sites": sites,
                "active_sites": active_sites,
                "spent_this_month_micros": spent_this_month_micros,
                "open_guard_incidents": open_guard_incidents,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sites = d.pop("sites")

        active_sites = d.pop("active_sites")

        spent_this_month_micros = d.pop("spent_this_month_micros")

        open_guard_incidents = d.pop("open_guard_incidents")

        agency_seo_overview_summary_totals = cls(
            sites=sites,
            active_sites=active_sites,
            spent_this_month_micros=spent_this_month_micros,
            open_guard_incidents=open_guard_incidents,
        )

        agency_seo_overview_summary_totals.additional_properties = d
        return agency_seo_overview_summary_totals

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
