from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="DataRetentionPolicy")


@_attrs_define
class DataRetentionPolicy:
    """How long the platform keeps runtime (Falco) detections and the evidence about a deleted site (Q72; owner D27: 90
    days of evidence, then purge). One platform-wide row, edited in the admin console under Security → Data retention.

        Attributes:
            runtime_detection_days (int): Days a detection at warning or above is kept. Example: 90.
            runtime_notice_days (int): Days a notice-level detection is kept. Example: 14.
            evidence_days (int): Days after a site's deletion that its abuse reports and link placements are kept. The
                site's data is still destroyed on the date the customer was shown; only the record those rows point at waits for
                this window. Example: 90.
            configured (bool): Whether a row exists; `false` means these are untouched defaults. Example: False.
            changed_by (str): Who last changed it. Empty when nobody has.
            updated_at (datetime.datetime | None): When it was last changed; null when never.
    """

    runtime_detection_days: int
    runtime_notice_days: int
    evidence_days: int
    configured: bool
    changed_by: str
    updated_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        runtime_detection_days = self.runtime_detection_days

        runtime_notice_days = self.runtime_notice_days

        evidence_days = self.evidence_days

        configured = self.configured

        changed_by = self.changed_by

        updated_at: None | str
        if isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "runtime_detection_days": runtime_detection_days,
                "runtime_notice_days": runtime_notice_days,
                "evidence_days": evidence_days,
                "configured": configured,
                "changed_by": changed_by,
                "updated_at": updated_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        runtime_detection_days = d.pop("runtime_detection_days")

        runtime_notice_days = d.pop("runtime_notice_days")

        evidence_days = d.pop("evidence_days")

        configured = d.pop("configured")

        changed_by = d.pop("changed_by")

        def _parse_updated_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        updated_at = _parse_updated_at(d.pop("updated_at"))

        data_retention_policy = cls(
            runtime_detection_days=runtime_detection_days,
            runtime_notice_days=runtime_notice_days,
            evidence_days=evidence_days,
            configured=configured,
            changed_by=changed_by,
            updated_at=updated_at,
        )

        return data_retention_policy
