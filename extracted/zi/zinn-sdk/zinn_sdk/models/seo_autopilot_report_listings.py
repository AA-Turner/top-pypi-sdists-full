from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_report_listings_by_state import SeoAutopilotReportListingsByState
    from ..models.seo_autopilot_report_listings_live_item import SeoAutopilotReportListingsLiveItem


T = TypeVar("T", bound="SeoAutopilotReportListings")


@_attrs_define
class SeoAutopilotReportListings:
    """
    Attributes:
        by_state (SeoAutopilotReportListingsByState):
        live (list[SeoAutopilotReportListingsLiveItem]):
        nap_score_avg (int | None):
        open_tasks (int):
    """

    by_state: SeoAutopilotReportListingsByState
    live: list[SeoAutopilotReportListingsLiveItem]
    nap_score_avg: int | None
    open_tasks: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        by_state = self.by_state.to_dict()

        live = []
        for live_item_data in self.live:
            live_item = live_item_data.to_dict()
            live.append(live_item)

        nap_score_avg: int | None
        nap_score_avg = self.nap_score_avg

        open_tasks = self.open_tasks

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "by_state": by_state,
                "live": live,
                "nap_score_avg": nap_score_avg,
                "open_tasks": open_tasks,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_report_listings_by_state import SeoAutopilotReportListingsByState  # noqa: PLC0415
        from ..models.seo_autopilot_report_listings_live_item import SeoAutopilotReportListingsLiveItem  # noqa: PLC0415

        d = dict(src_dict)
        by_state = SeoAutopilotReportListingsByState.from_dict(d.pop("by_state"))

        live = []
        _live = d.pop("live")
        for live_item_data in _live:
            live_item = SeoAutopilotReportListingsLiveItem.from_dict(live_item_data)

            live.append(live_item)

        def _parse_nap_score_avg(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        nap_score_avg = _parse_nap_score_avg(d.pop("nap_score_avg"))

        open_tasks = d.pop("open_tasks")

        seo_autopilot_report_listings = cls(
            by_state=by_state,
            live=live,
            nap_score_avg=nap_score_avg,
            open_tasks=open_tasks,
        )

        seo_autopilot_report_listings.additional_properties = d
        return seo_autopilot_report_listings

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
