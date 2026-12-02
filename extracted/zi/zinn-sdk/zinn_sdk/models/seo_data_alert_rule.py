from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_data_alert_rule_when import SeoDataAlertRuleWhen

T = TypeVar("T", bound="SeoDataAlertRule")


@_attrs_define
class SeoDataAlertRule:
    """
    Attributes:
        metric (str):
        when (SeoDataAlertRuleWhen):
        by (str): A decimal number of 0 or more (more than 0 for drops / rises).
    """

    metric: str
    when: SeoDataAlertRuleWhen
    by: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        metric = self.metric

        when = self.when.value

        by = self.by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "metric": metric,
                "when": when,
                "by": by,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        metric = d.pop("metric")

        when = SeoDataAlertRuleWhen(d.pop("when"))

        by = d.pop("by")

        seo_data_alert_rule = cls(
            metric=metric,
            when=when,
            by=by,
        )

        seo_data_alert_rule.additional_properties = d
        return seo_data_alert_rule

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
