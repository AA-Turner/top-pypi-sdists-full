from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_rule_catalogue_metrics_item import AdsRuleCatalogueMetricsItem


T = TypeVar("T", bound="AdsRuleCatalogue")


@_attrs_define
class AdsRuleCatalogue:
    """
    Attributes:
        metrics (list[AdsRuleCatalogueMetricsItem]):
        windows (list[int]):
        comparators (list[str]):
        actions (list[str]):
        pct_min (int):
        pct_max (int):
        cooldown_min (int):
        cooldown_max (int):
        preview_days_max (int):
    """

    metrics: list[AdsRuleCatalogueMetricsItem]
    windows: list[int]
    comparators: list[str]
    actions: list[str]
    pct_min: int
    pct_max: int
    cooldown_min: int
    cooldown_max: int
    preview_days_max: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        metrics = []
        for metrics_item_data in self.metrics:
            metrics_item = metrics_item_data.to_dict()
            metrics.append(metrics_item)

        windows = self.windows

        comparators = self.comparators

        actions = self.actions

        pct_min = self.pct_min

        pct_max = self.pct_max

        cooldown_min = self.cooldown_min

        cooldown_max = self.cooldown_max

        preview_days_max = self.preview_days_max

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "metrics": metrics,
                "windows": windows,
                "comparators": comparators,
                "actions": actions,
                "pct_min": pct_min,
                "pct_max": pct_max,
                "cooldown_min": cooldown_min,
                "cooldown_max": cooldown_max,
                "preview_days_max": preview_days_max,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_rule_catalogue_metrics_item import AdsRuleCatalogueMetricsItem  # noqa: PLC0415

        d = dict(src_dict)
        metrics = []
        _metrics = d.pop("metrics")
        for metrics_item_data in _metrics:
            metrics_item = AdsRuleCatalogueMetricsItem.from_dict(metrics_item_data)

            metrics.append(metrics_item)

        windows = cast(list[int], d.pop("windows"))

        comparators = cast(list[str], d.pop("comparators"))

        actions = cast(list[str], d.pop("actions"))

        pct_min = d.pop("pct_min")

        pct_max = d.pop("pct_max")

        cooldown_min = d.pop("cooldown_min")

        cooldown_max = d.pop("cooldown_max")

        preview_days_max = d.pop("preview_days_max")

        ads_rule_catalogue = cls(
            metrics=metrics,
            windows=windows,
            comparators=comparators,
            actions=actions,
            pct_min=pct_min,
            pct_max=pct_max,
            cooldown_min=cooldown_min,
            cooldown_max=cooldown_max,
            preview_days_max=preview_days_max,
        )

        ads_rule_catalogue.additional_properties = d
        return ads_rule_catalogue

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
