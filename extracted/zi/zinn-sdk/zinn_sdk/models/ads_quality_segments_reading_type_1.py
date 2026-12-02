from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_quality_segments_reading_type_1_state import AdsQualitySegmentsReadingType1State
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ads_quality_segment import AdsQualitySegment
    from ..models.ads_quality_segments_reading_type_1_account import AdsQualitySegmentsReadingType1Account
    from ..models.ads_quality_segments_reading_type_1_thresholds import AdsQualitySegmentsReadingType1Thresholds


T = TypeVar("T", bound="AdsQualitySegmentsReadingType1")


@_attrs_define
class AdsQualitySegmentsReadingType1:
    """
    Attributes:
        state (AdsQualitySegmentsReadingType1State):
        day (datetime.date):
        window_days (int):
        account (AdsQualitySegmentsReadingType1Account):
        segments (list[AdsQualitySegment]):
        thresholds (AdsQualitySegmentsReadingType1Thresholds | Unset):
        currency (str | Unset):
    """

    state: AdsQualitySegmentsReadingType1State
    day: datetime.date
    window_days: int
    account: AdsQualitySegmentsReadingType1Account
    segments: list[AdsQualitySegment]
    thresholds: AdsQualitySegmentsReadingType1Thresholds | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        day = self.day.isoformat()

        window_days = self.window_days

        account = self.account.to_dict()

        segments = []
        for segments_item_data in self.segments:
            segments_item = segments_item_data.to_dict()
            segments.append(segments_item)

        thresholds: dict[str, Any] | Unset = UNSET
        if not isinstance(self.thresholds, Unset):
            thresholds = self.thresholds.to_dict()

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
                "day": day,
                "window_days": window_days,
                "account": account,
                "segments": segments,
            }
        )
        if thresholds is not UNSET:
            field_dict["thresholds"] = thresholds
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_quality_segment import AdsQualitySegment  # noqa: PLC0415
        from ..models.ads_quality_segments_reading_type_1_account import AdsQualitySegmentsReadingType1Account  # noqa: PLC0415
        from ..models.ads_quality_segments_reading_type_1_thresholds import AdsQualitySegmentsReadingType1Thresholds  # noqa: PLC0415

        d = dict(src_dict)
        state = AdsQualitySegmentsReadingType1State(d.pop("state"))

        day = datetime.date.fromisoformat(d.pop("day"))

        window_days = d.pop("window_days")

        account = AdsQualitySegmentsReadingType1Account.from_dict(d.pop("account"))

        segments = []
        _segments = d.pop("segments")
        for segments_item_data in _segments:
            segments_item = AdsQualitySegment.from_dict(segments_item_data)

            segments.append(segments_item)

        _thresholds = d.pop("thresholds", UNSET)
        thresholds: AdsQualitySegmentsReadingType1Thresholds | Unset
        if isinstance(_thresholds, Unset):
            thresholds = UNSET
        else:
            thresholds = AdsQualitySegmentsReadingType1Thresholds.from_dict(_thresholds)

        currency = d.pop("currency", UNSET)

        ads_quality_segments_reading_type_1 = cls(
            state=state,
            day=day,
            window_days=window_days,
            account=account,
            segments=segments,
            thresholds=thresholds,
            currency=currency,
        )

        ads_quality_segments_reading_type_1.additional_properties = d
        return ads_quality_segments_reading_type_1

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
