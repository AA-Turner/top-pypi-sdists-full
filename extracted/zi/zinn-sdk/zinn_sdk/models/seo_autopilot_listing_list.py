from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_listing import SeoAutopilotListing
    from ..models.seo_autopilot_listing_summary import SeoAutopilotListingSummary


T = TypeVar("T", bound="SeoAutopilotListingList")


@_attrs_define
class SeoAutopilotListingList:
    """
    Attributes:
        data (list[SeoAutopilotListing]):
        total (int):
        summary (SeoAutopilotListingSummary): Counts over ALL the org's listings (not just the page), for the summary
            strip.
    """

    data: list[SeoAutopilotListing]
    total: int
    summary: SeoAutopilotListingSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        summary = self.summary.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "summary": summary,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_listing import SeoAutopilotListing  # noqa: PLC0415
        from ..models.seo_autopilot_listing_summary import SeoAutopilotListingSummary  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SeoAutopilotListing.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        summary = SeoAutopilotListingSummary.from_dict(d.pop("summary"))

        seo_autopilot_listing_list = cls(
            data=data,
            total=total,
            summary=summary,
        )

        seo_autopilot_listing_list.additional_properties = d
        return seo_autopilot_listing_list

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
