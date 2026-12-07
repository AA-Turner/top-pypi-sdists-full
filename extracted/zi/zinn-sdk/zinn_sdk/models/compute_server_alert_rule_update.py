from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ComputeServerAlertRuleUpdate")


@_attrs_define
class ComputeServerAlertRuleUpdate:
    """
    Attributes:
        enabled (bool | Unset):
        threshold_percent (int | Unset):
        for_minutes (int | Unset):
    """

    enabled: bool | Unset = UNSET
    threshold_percent: int | Unset = UNSET
    for_minutes: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        threshold_percent = self.threshold_percent

        for_minutes = self.for_minutes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if threshold_percent is not UNSET:
            field_dict["thresholdPercent"] = threshold_percent
        if for_minutes is not UNSET:
            field_dict["forMinutes"] = for_minutes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled", UNSET)

        threshold_percent = d.pop("thresholdPercent", UNSET)

        for_minutes = d.pop("forMinutes", UNSET)

        compute_server_alert_rule_update = cls(
            enabled=enabled,
            threshold_percent=threshold_percent,
            for_minutes=for_minutes,
        )

        compute_server_alert_rule_update.additional_properties = d
        return compute_server_alert_rule_update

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
