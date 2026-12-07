from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.compute_server_alert_rule_metric import ComputeServerAlertRuleMetric

T = TypeVar("T", bound="ComputeServerAlertRule")


@_attrs_define
class ComputeServerAlertRule:
    """One alert rule on a server.

    Attributes:
        id (UUID):
        server_id (UUID):
        metric (ComputeServerAlertRuleMetric):
        threshold_percent (int):
        for_minutes (int):
        enabled (bool):
        firing_since (datetime.datetime | None): When the current episode was reported; null when the reading is under
            the line.
    """

    id: UUID
    server_id: UUID
    metric: ComputeServerAlertRuleMetric
    threshold_percent: int
    for_minutes: int
    enabled: bool
    firing_since: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        server_id = str(self.server_id)

        metric = self.metric.value

        threshold_percent = self.threshold_percent

        for_minutes = self.for_minutes

        enabled = self.enabled

        firing_since: None | str
        if isinstance(self.firing_since, datetime.datetime):
            firing_since = self.firing_since.isoformat()
        else:
            firing_since = self.firing_since

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "serverId": server_id,
                "metric": metric,
                "thresholdPercent": threshold_percent,
                "forMinutes": for_minutes,
                "enabled": enabled,
                "firingSince": firing_since,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        server_id = UUID(d.pop("serverId"))

        metric = ComputeServerAlertRuleMetric(d.pop("metric"))

        threshold_percent = d.pop("thresholdPercent")

        for_minutes = d.pop("forMinutes")

        enabled = d.pop("enabled")

        def _parse_firing_since(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                firing_since_type_0 = datetime.datetime.fromisoformat(data)

                return firing_since_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        firing_since = _parse_firing_since(d.pop("firingSince"))

        compute_server_alert_rule = cls(
            id=id,
            server_id=server_id,
            metric=metric,
            threshold_percent=threshold_percent,
            for_minutes=for_minutes,
            enabled=enabled,
            firing_since=firing_since,
        )

        compute_server_alert_rule.additional_properties = d
        return compute_server_alert_rule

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
