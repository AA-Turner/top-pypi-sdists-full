from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_tracking_event import AdsTrackingEvent
    from ..models.ads_tracking_events_page_window import AdsTrackingEventsPageWindow
    from ..models.ads_tracking_events_summary import AdsTrackingEventsSummary
    from ..models.page_meta import PageMeta


T = TypeVar("T", bound="AdsTrackingEventsPage")


@_attrs_define
class AdsTrackingEventsPage:
    """
    Attributes:
        data (list[AdsTrackingEvent]):
        page (PageMeta):
        summary (list[AdsTrackingEventsSummary]): Per network, for the same window and filters.
        window (AdsTrackingEventsPageWindow):
    """

    data: list[AdsTrackingEvent]
    page: PageMeta
    summary: list[AdsTrackingEventsSummary]
    window: AdsTrackingEventsPageWindow
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        summary = []
        for summary_item_data in self.summary:
            summary_item = summary_item_data.to_dict()
            summary.append(summary_item)

        window = self.window.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "summary": summary,
                "window": window,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_tracking_event import AdsTrackingEvent  # noqa: PLC0415
        from ..models.ads_tracking_events_page_window import AdsTrackingEventsPageWindow  # noqa: PLC0415
        from ..models.ads_tracking_events_summary import AdsTrackingEventsSummary  # noqa: PLC0415
        from ..models.page_meta import PageMeta  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsTrackingEvent.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        summary = []
        _summary = d.pop("summary")
        for summary_item_data in _summary:
            summary_item = AdsTrackingEventsSummary.from_dict(summary_item_data)

            summary.append(summary_item)

        window = AdsTrackingEventsPageWindow.from_dict(d.pop("window"))

        ads_tracking_events_page = cls(
            data=data,
            page=page,
            summary=summary,
            window=window,
        )

        ads_tracking_events_page.additional_properties = d
        return ads_tracking_events_page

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
