from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminTerminateComputeServerBody")


@_attrs_define
class AdminTerminateComputeServerBody:
    """
    Attributes:
        reason (str): Why staff ended the server (stored in the audit row).
    """

    reason: str

    def to_dict(self) -> dict[str, Any]:
        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reason = d.pop("reason")

        admin_terminate_compute_server_body = cls(
            reason=reason,
        )

        return admin_terminate_compute_server_body
