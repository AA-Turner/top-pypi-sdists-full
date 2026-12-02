from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_quality_segments_mode import AdsQualitySegmentsMode

if TYPE_CHECKING:
    from ..models.ads_quality_segments_reading_type_1 import AdsQualitySegmentsReadingType1
    from ..models.ads_quality_segments_thresholds_item import AdsQualitySegmentsThresholdsItem


T = TypeVar("T", bound="AdsQualitySegments")


@_attrs_define
class AdsQualitySegments:
    """
    Attributes:
        mode (AdsQualitySegmentsMode):
        mode_recommended (str):
        thresholds (list[AdsQualitySegmentsThresholdsItem]):
        min_account_activations (int):
        pending_changes (int): Proposals waiting in the change queue.
        reading (AdsQualitySegmentsReadingType1 | None):
    """

    mode: AdsQualitySegmentsMode
    mode_recommended: str
    thresholds: list[AdsQualitySegmentsThresholdsItem]
    min_account_activations: int
    pending_changes: int
    reading: AdsQualitySegmentsReadingType1 | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_quality_segments_reading_type_1 import AdsQualitySegmentsReadingType1  # noqa: PLC0415

        mode = self.mode.value

        mode_recommended = self.mode_recommended

        thresholds = []
        for thresholds_item_data in self.thresholds:
            thresholds_item = thresholds_item_data.to_dict()
            thresholds.append(thresholds_item)

        min_account_activations = self.min_account_activations

        pending_changes = self.pending_changes

        reading: dict[str, Any] | None
        if isinstance(self.reading, AdsQualitySegmentsReadingType1):
            reading = self.reading.to_dict()
        else:
            reading = self.reading

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mode": mode,
                "mode_recommended": mode_recommended,
                "thresholds": thresholds,
                "min_account_activations": min_account_activations,
                "pending_changes": pending_changes,
                "reading": reading,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_quality_segments_reading_type_1 import AdsQualitySegmentsReadingType1  # noqa: PLC0415
        from ..models.ads_quality_segments_thresholds_item import AdsQualitySegmentsThresholdsItem  # noqa: PLC0415

        d = dict(src_dict)
        mode = AdsQualitySegmentsMode(d.pop("mode"))

        mode_recommended = d.pop("mode_recommended")

        thresholds = []
        _thresholds = d.pop("thresholds")
        for thresholds_item_data in _thresholds:
            thresholds_item = AdsQualitySegmentsThresholdsItem.from_dict(thresholds_item_data)

            thresholds.append(thresholds_item)

        min_account_activations = d.pop("min_account_activations")

        pending_changes = d.pop("pending_changes")

        def _parse_reading(data: object) -> AdsQualitySegmentsReadingType1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                reading_type_1 = AdsQualitySegmentsReadingType1.from_dict(data)

                return reading_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsQualitySegmentsReadingType1 | None, data)

        reading = _parse_reading(d.pop("reading"))

        ads_quality_segments = cls(
            mode=mode,
            mode_recommended=mode_recommended,
            thresholds=thresholds,
            min_account_activations=min_account_activations,
            pending_changes=pending_changes,
            reading=reading,
        )

        ads_quality_segments.additional_properties = d
        return ads_quality_segments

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
