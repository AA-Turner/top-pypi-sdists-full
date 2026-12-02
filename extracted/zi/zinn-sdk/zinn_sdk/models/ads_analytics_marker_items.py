from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_analytics_marker_items_changes import AdsAnalyticsMarkerItemsChanges
    from ..models.ads_analytics_marker_items_google import AdsAnalyticsMarkerItemsGoogle


T = TypeVar("T", bound="AdsAnalyticsMarkerItems")


@_attrs_define
class AdsAnalyticsMarkerItems:
    """
    Attributes:
        first_day (datetime.date):
        last_day (datetime.date):
        offset (int):
        limit (int):
        changes (AdsAnalyticsMarkerItemsChanges):
        google (AdsAnalyticsMarkerItemsGoogle):
    """

    first_day: datetime.date
    last_day: datetime.date
    offset: int
    limit: int
    changes: AdsAnalyticsMarkerItemsChanges
    google: AdsAnalyticsMarkerItemsGoogle
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        first_day = self.first_day.isoformat()

        last_day = self.last_day.isoformat()

        offset = self.offset

        limit = self.limit

        changes = self.changes.to_dict()

        google = self.google.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "first_day": first_day,
                "last_day": last_day,
                "offset": offset,
                "limit": limit,
                "changes": changes,
                "google": google,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_analytics_marker_items_changes import AdsAnalyticsMarkerItemsChanges  # noqa: PLC0415
        from ..models.ads_analytics_marker_items_google import AdsAnalyticsMarkerItemsGoogle  # noqa: PLC0415

        d = dict(src_dict)
        first_day = datetime.date.fromisoformat(d.pop("first_day"))

        last_day = datetime.date.fromisoformat(d.pop("last_day"))

        offset = d.pop("offset")

        limit = d.pop("limit")

        changes = AdsAnalyticsMarkerItemsChanges.from_dict(d.pop("changes"))

        google = AdsAnalyticsMarkerItemsGoogle.from_dict(d.pop("google"))

        ads_analytics_marker_items = cls(
            first_day=first_day,
            last_day=last_day,
            offset=offset,
            limit=limit,
            changes=changes,
            google=google,
        )

        ads_analytics_marker_items.additional_properties = d
        return ads_analytics_marker_items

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
