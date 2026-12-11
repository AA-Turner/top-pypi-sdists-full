from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_report_links_built_this_month_item import SeoAutopilotReportLinksBuiltThisMonthItem


T = TypeVar("T", bound="SeoAutopilotReportLinks")


@_attrs_define
class SeoAutopilotReportLinks:
    """
    Attributes:
        built_this_month (list[SeoAutopilotReportLinksBuiltThisMonthItem]):
        live_total (int):
        dropped_total (int):
    """

    built_this_month: list[SeoAutopilotReportLinksBuiltThisMonthItem]
    live_total: int
    dropped_total: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        built_this_month = []
        for built_this_month_item_data in self.built_this_month:
            built_this_month_item = built_this_month_item_data.to_dict()
            built_this_month.append(built_this_month_item)

        live_total = self.live_total

        dropped_total = self.dropped_total

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "built_this_month": built_this_month,
                "live_total": live_total,
                "dropped_total": dropped_total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_report_links_built_this_month_item import SeoAutopilotReportLinksBuiltThisMonthItem  # noqa: PLC0415

        d = dict(src_dict)
        built_this_month = []
        _built_this_month = d.pop("built_this_month")
        for built_this_month_item_data in _built_this_month:
            built_this_month_item = SeoAutopilotReportLinksBuiltThisMonthItem.from_dict(built_this_month_item_data)

            built_this_month.append(built_this_month_item)

        live_total = d.pop("live_total")

        dropped_total = d.pop("dropped_total")

        seo_autopilot_report_links = cls(
            built_this_month=built_this_month,
            live_total=live_total,
            dropped_total=dropped_total,
        )

        seo_autopilot_report_links.additional_properties = d
        return seo_autopilot_report_links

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
