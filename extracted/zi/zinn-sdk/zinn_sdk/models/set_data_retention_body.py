from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetDataRetentionBody")


@_attrs_define
class SetDataRetentionBody:
    """
    Attributes:
        runtime_detection_days (int):  Example: 90.
        runtime_notice_days (int):  Example: 14.
        evidence_days (int):  Example: 90.
    """

    runtime_detection_days: int
    runtime_notice_days: int
    evidence_days: int

    def to_dict(self) -> dict[str, Any]:
        runtime_detection_days = self.runtime_detection_days

        runtime_notice_days = self.runtime_notice_days

        evidence_days = self.evidence_days

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "runtime_detection_days": runtime_detection_days,
                "runtime_notice_days": runtime_notice_days,
                "evidence_days": evidence_days,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        runtime_detection_days = d.pop("runtime_detection_days")

        runtime_notice_days = d.pop("runtime_notice_days")

        evidence_days = d.pop("evidence_days")

        set_data_retention_body = cls(
            runtime_detection_days=runtime_detection_days,
            runtime_notice_days=runtime_notice_days,
            evidence_days=evidence_days,
        )

        return set_data_retention_body
