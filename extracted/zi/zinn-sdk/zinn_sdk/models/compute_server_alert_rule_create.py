from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_alert_rule_create_metric import ComputeServerAlertRuleCreateMetric

T = TypeVar("T", bound="ComputeServerAlertRuleCreate")


@_attrs_define
class ComputeServerAlertRuleCreate:
    """
    Attributes:
        metric (ComputeServerAlertRuleCreateMetric):
        threshold_percent (int):
        for_minutes (int):
    """

    metric: ComputeServerAlertRuleCreateMetric
    threshold_percent: int
    for_minutes: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        metric = self.metric.value

        threshold_percent = self.threshold_percent

        for_minutes = self.for_minutes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "metric": metric,
                "thresholdPercent": threshold_percent,
                "forMinutes": for_minutes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        metric = ComputeServerAlertRuleCreateMetric(d.pop("metric"))

        threshold_percent = d.pop("thresholdPercent")

        for_minutes = d.pop("forMinutes")

        compute_server_alert_rule_create = cls(
            metric=metric,
            threshold_percent=threshold_percent,
            for_minutes=for_minutes,
        )

        compute_server_alert_rule_create.additional_properties = d
        return compute_server_alert_rule_create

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
