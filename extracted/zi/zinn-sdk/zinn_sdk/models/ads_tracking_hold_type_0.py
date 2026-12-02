from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_tracking_hold_type_0_reason import AdsTrackingHoldType0Reason
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdsTrackingHoldType0")


@_attrs_define
class AdsTrackingHoldType0:
    """Why the autopilot is not judging this account today (za-116), or null.

    Attributes:
        reason (AdsTrackingHoldType0Reason | Unset):
        status (str | Unset):
        gap_pct (int | None | Unset):
        real (int | Unset):
        credited (int | None | Unset):
        day (datetime.date | Unset):
    """

    reason: AdsTrackingHoldType0Reason | Unset = UNSET
    status: str | Unset = UNSET
    gap_pct: int | None | Unset = UNSET
    real: int | Unset = UNSET
    credited: int | None | Unset = UNSET
    day: datetime.date | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        reason: str | Unset = UNSET
        if not isinstance(self.reason, Unset):
            reason = self.reason.value

        status = self.status

        gap_pct: int | None | Unset
        if isinstance(self.gap_pct, Unset):
            gap_pct = UNSET
        else:
            gap_pct = self.gap_pct

        real = self.real

        credited: int | None | Unset
        if isinstance(self.credited, Unset):
            credited = UNSET
        else:
            credited = self.credited

        day: str | Unset = UNSET
        if not isinstance(self.day, Unset):
            day = self.day.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if reason is not UNSET:
            field_dict["reason"] = reason
        if status is not UNSET:
            field_dict["status"] = status
        if gap_pct is not UNSET:
            field_dict["gap_pct"] = gap_pct
        if real is not UNSET:
            field_dict["real"] = real
        if credited is not UNSET:
            field_dict["credited"] = credited
        if day is not UNSET:
            field_dict["day"] = day

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _reason = d.pop("reason", UNSET)
        reason: AdsTrackingHoldType0Reason | Unset
        if isinstance(_reason, Unset):
            reason = UNSET
        else:
            reason = AdsTrackingHoldType0Reason(_reason)

        status = d.pop("status", UNSET)

        def _parse_gap_pct(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        gap_pct = _parse_gap_pct(d.pop("gap_pct", UNSET))

        real = d.pop("real", UNSET)

        def _parse_credited(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        credited = _parse_credited(d.pop("credited", UNSET))

        _day = d.pop("day", UNSET)
        day: datetime.date | Unset
        if isinstance(_day, Unset):
            day = UNSET
        else:
            day = datetime.date.fromisoformat(_day)

        ads_tracking_hold_type_0 = cls(
            reason=reason,
            status=status,
            gap_pct=gap_pct,
            real=real,
            credited=credited,
            day=day,
        )

        ads_tracking_hold_type_0.additional_properties = d
        return ads_tracking_hold_type_0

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
