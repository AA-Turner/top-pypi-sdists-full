from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_product_analytics_stages_item import AdsProductAnalyticsStagesItem

if TYPE_CHECKING:
    from ..models.ads_product_analytics_quality import AdsProductAnalyticsQuality
    from ..models.ads_product_source import AdsProductSource


T = TypeVar("T", bound="AdsProductAnalytics")


@_attrs_define
class AdsProductAnalytics:
    """
    Attributes:
        source (AdsProductSource | None):
        regions (list[str]):
        stages (list[AdsProductAnalyticsStagesItem]):
        quality (AdsProductAnalyticsQuality):
    """

    source: AdsProductSource | None
    regions: list[str]
    stages: list[AdsProductAnalyticsStagesItem]
    quality: AdsProductAnalyticsQuality
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.ads_product_source import AdsProductSource  # noqa: PLC0415

        source: dict[str, Any] | None
        if isinstance(self.source, AdsProductSource):
            source = self.source.to_dict()
        else:
            source = self.source

        regions = self.regions

        stages = []
        for stages_item_data in self.stages:
            stages_item = stages_item_data.value
            stages.append(stages_item)

        quality = self.quality.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "source": source,
                "regions": regions,
                "stages": stages,
                "quality": quality,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_product_analytics_quality import AdsProductAnalyticsQuality  # noqa: PLC0415
        from ..models.ads_product_source import AdsProductSource  # noqa: PLC0415

        d = dict(src_dict)

        def _parse_source(data: object) -> AdsProductSource | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                source_type_0 = AdsProductSource.from_dict(data)

                return source_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdsProductSource | None, data)

        source = _parse_source(d.pop("source"))

        regions = cast(list[str], d.pop("regions"))

        stages = []
        _stages = d.pop("stages")
        for stages_item_data in _stages:
            stages_item = AdsProductAnalyticsStagesItem(stages_item_data)

            stages.append(stages_item)

        quality = AdsProductAnalyticsQuality.from_dict(d.pop("quality"))

        ads_product_analytics = cls(
            source=source,
            regions=regions,
            stages=stages,
            quality=quality,
        )

        ads_product_analytics.additional_properties = d
        return ads_product_analytics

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
