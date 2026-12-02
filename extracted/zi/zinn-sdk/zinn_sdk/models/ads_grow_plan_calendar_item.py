from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_grow_plan_calendar_item_kind import AdsGrowPlanCalendarItemKind
from ..models.ads_grow_plan_calendar_item_peak import AdsGrowPlanCalendarItemPeak
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsGrowPlanCalendarItem")


@_attrs_define
class AdsGrowPlanCalendarItem:
    """
    Attributes:
        on (datetime.date):
        kind (AdsGrowPlanCalendarItemKind):
        in_days (int):
        peak (AdsGrowPlanCalendarItemPeak | Unset):
        review_id (UUID | Unset):
        title (str | Unset):
        connection_id (UUID | Unset):
    """

    on: datetime.date
    kind: AdsGrowPlanCalendarItemKind
    in_days: int
    peak: AdsGrowPlanCalendarItemPeak | Unset = UNSET
    review_id: UUID | Unset = UNSET
    title: str | Unset = UNSET
    connection_id: UUID | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        on = self.on.isoformat()

        kind = self.kind.value

        in_days = self.in_days

        peak: str | Unset = UNSET
        if not isinstance(self.peak, Unset):
            peak = self.peak.value

        review_id: str | Unset = UNSET
        if not isinstance(self.review_id, Unset):
            review_id = str(self.review_id)

        title = self.title

        connection_id: str | Unset = UNSET
        if not isinstance(self.connection_id, Unset):
            connection_id = str(self.connection_id)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "on": on,
                "kind": kind,
                "in_days": in_days,
            }
        )
        if peak is not UNSET:
            field_dict["peak"] = peak
        if review_id is not UNSET:
            field_dict["review_id"] = review_id
        if title is not UNSET:
            field_dict["title"] = title
        if connection_id is not UNSET:
            field_dict["connection_id"] = connection_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        on = datetime.date.fromisoformat(d.pop("on"))

        kind = AdsGrowPlanCalendarItemKind(d.pop("kind"))

        in_days = d.pop("in_days")

        _peak = d.pop("peak", UNSET)
        peak: AdsGrowPlanCalendarItemPeak | Unset
        if isinstance(_peak, Unset):
            peak = UNSET
        else:
            peak = AdsGrowPlanCalendarItemPeak(_peak)

        _review_id = d.pop("review_id", UNSET)
        review_id: UUID | Unset
        if isinstance(_review_id, Unset):
            review_id = UNSET
        else:
            review_id = UUID(_review_id)

        title = d.pop("title", UNSET)

        _connection_id = d.pop("connection_id", UNSET)
        connection_id: UUID | Unset
        if isinstance(_connection_id, Unset):
            connection_id = UNSET
        else:
            connection_id = UUID(_connection_id)

        ads_grow_plan_calendar_item = cls(
            on=on,
            kind=kind,
            in_days=in_days,
            peak=peak,
            review_id=review_id,
            title=title,
            connection_id=connection_id,
        )

        ads_grow_plan_calendar_item.additional_properties = d
        return ads_grow_plan_calendar_item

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
