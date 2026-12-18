from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_report_premium_directories_bought_item import (
        SeoAutopilotReportPremiumDirectoriesBoughtItem,
    )


T = TypeVar("T", bound="SeoAutopilotReportPremiumDirectories")


@_attrs_define
class SeoAutopilotReportPremiumDirectories:
    """The optional paid premium directories (Loyalty bonus): how many the card offers now, and every one bought (any
    month), `in_progress` while staff list it.

        Attributes:
            offered (int):
            bought (list[SeoAutopilotReportPremiumDirectoriesBoughtItem]):
    """

    offered: int
    bought: list[SeoAutopilotReportPremiumDirectoriesBoughtItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        offered = self.offered

        bought = []
        for bought_item_data in self.bought:
            bought_item = bought_item_data.to_dict()
            bought.append(bought_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "offered": offered,
                "bought": bought,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_report_premium_directories_bought_item import (
            SeoAutopilotReportPremiumDirectoriesBoughtItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        offered = d.pop("offered")

        bought = []
        _bought = d.pop("bought")
        for bought_item_data in _bought:
            bought_item = SeoAutopilotReportPremiumDirectoriesBoughtItem.from_dict(bought_item_data)

            bought.append(bought_item)

        seo_autopilot_report_premium_directories = cls(
            offered=offered,
            bought=bought,
        )

        seo_autopilot_report_premium_directories.additional_properties = d
        return seo_autopilot_report_premium_directories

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
