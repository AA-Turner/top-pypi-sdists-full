from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_data_source_spec_key import SeoDataSourceSpecKey
from ..models.seo_data_source_spec_key_fields_item import SeoDataSourceSpecKeyFieldsItem
from ..models.seo_data_source_spec_tier import SeoDataSourceSpecTier

if TYPE_CHECKING:
    from ..models.seo_data_metric_spec import SeoDataMetricSpec


T = TypeVar("T", bound="SeoDataSourceSpec")


@_attrs_define
class SeoDataSourceSpec:
    """
    Attributes:
        key (SeoDataSourceSpecKey):
        name (str):
        tier (SeoDataSourceSpecTier):
        attribution (str): Printed beside every value from this source.
        attribution_url (str):
        key_url (str): Where the site owner gets a key ("" for Zinn® Authority).
        free_key (bool):
        key_fields (list[SeoDataSourceSpecKeyFieldsItem]):
        unit (str): The unit the vendor counts the allowance in.
        plan_note (str):
        metrics (list[SeoDataMetricSpec]):
    """

    key: SeoDataSourceSpecKey
    name: str
    tier: SeoDataSourceSpecTier
    attribution: str
    attribution_url: str
    key_url: str
    free_key: bool
    key_fields: list[SeoDataSourceSpecKeyFieldsItem]
    unit: str
    plan_note: str
    metrics: list[SeoDataMetricSpec]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key.value

        name = self.name

        tier = self.tier.value

        attribution = self.attribution

        attribution_url = self.attribution_url

        key_url = self.key_url

        free_key = self.free_key

        key_fields = []
        for key_fields_item_data in self.key_fields:
            key_fields_item = key_fields_item_data.value
            key_fields.append(key_fields_item)

        unit = self.unit

        plan_note = self.plan_note

        metrics = []
        for metrics_item_data in self.metrics:
            metrics_item = metrics_item_data.to_dict()
            metrics.append(metrics_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "name": name,
                "tier": tier,
                "attribution": attribution,
                "attribution_url": attribution_url,
                "key_url": key_url,
                "free_key": free_key,
                "key_fields": key_fields,
                "unit": unit,
                "plan_note": plan_note,
                "metrics": metrics,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_data_metric_spec import SeoDataMetricSpec  # noqa: PLC0415

        d = dict(src_dict)
        key = SeoDataSourceSpecKey(d.pop("key"))

        name = d.pop("name")

        tier = SeoDataSourceSpecTier(d.pop("tier"))

        attribution = d.pop("attribution")

        attribution_url = d.pop("attribution_url")

        key_url = d.pop("key_url")

        free_key = d.pop("free_key")

        key_fields = []
        _key_fields = d.pop("key_fields")
        for key_fields_item_data in _key_fields:
            key_fields_item = SeoDataSourceSpecKeyFieldsItem(key_fields_item_data)

            key_fields.append(key_fields_item)

        unit = d.pop("unit")

        plan_note = d.pop("plan_note")

        metrics = []
        _metrics = d.pop("metrics")
        for metrics_item_data in _metrics:
            metrics_item = SeoDataMetricSpec.from_dict(metrics_item_data)

            metrics.append(metrics_item)

        seo_data_source_spec = cls(
            key=key,
            name=name,
            tier=tier,
            attribution=attribution,
            attribution_url=attribution_url,
            key_url=key_url,
            free_key=free_key,
            key_fields=key_fields,
            unit=unit,
            plan_note=plan_note,
            metrics=metrics,
        )

        seo_data_source_spec.additional_properties = d
        return seo_data_source_spec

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
