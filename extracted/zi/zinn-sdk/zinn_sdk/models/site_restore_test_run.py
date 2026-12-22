from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SiteRestoreTestRun")


@_attrs_define
class SiteRestoreTestRun:
    """
    Attributes:
        queued (bool):
        reason (str): Empty when queued; otherwise `recent` or `not_in_good_standing`.
    """

    queued: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        queued = self.queued

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "queued": queued,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        queued = d.pop("queued")

        reason = d.pop("reason")

        site_restore_test_run = cls(
            queued=queued,
            reason=reason,
        )

        return site_restore_test_run
