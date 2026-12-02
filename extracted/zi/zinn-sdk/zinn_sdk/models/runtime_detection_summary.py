from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="RuntimeDetectionSummary")


@_attrs_define
class RuntimeDetectionSummary:
    """One thing the runtime sensor saw on a customer's site.

    ⛔ The sensor's raw output line is deliberately **not** on this schema. It carries absolute host paths, the site's
    host account handle and the server's own identifiers — the same disclosure `last_scan_error_code` exists to prevent,
    and on the footprint-free product line, naming the host is the thing the product is sold to avoid. Staff read the
    raw line on the admin runtime-detections endpoint.

        Attributes:
            rule (str): The detection rule that fired, e.g. `Read sensitive file untrusted`.
            priority (str): The rule's severity. Only `warning` and above reach this endpoint — informational detections are
                the overwhelming majority and are staff-facing only.
            detected_at (datetime.datetime):
            tags (list[str]): The rule's tags, e.g. `mitre_credential_access`.
    """

    rule: str
    priority: str
    detected_at: datetime.datetime
    tags: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rule = self.rule

        priority = self.priority

        detected_at = self.detected_at.isoformat()

        tags = self.tags

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rule": rule,
                "priority": priority,
                "detected_at": detected_at,
                "tags": tags,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rule = d.pop("rule")

        priority = d.pop("priority")

        detected_at = datetime.datetime.fromisoformat(d.pop("detected_at"))

        tags = cast(list[str], d.pop("tags"))

        runtime_detection_summary = cls(
            rule=rule,
            priority=priority,
            detected_at=detected_at,
            tags=tags,
        )

        runtime_detection_summary.additional_properties = d
        return runtime_detection_summary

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
