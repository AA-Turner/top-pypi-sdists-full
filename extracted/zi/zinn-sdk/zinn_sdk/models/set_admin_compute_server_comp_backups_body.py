from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetAdminComputeServerCompBackupsBody")


@_attrs_define
class SetAdminComputeServerCompBackupsBody:
    """
    Attributes:
        free (bool): true ticks free backups; false takes the tick off.
        reason (str): Why (stored in the audit row).
    """

    free: bool
    reason: str

    def to_dict(self) -> dict[str, Any]:
        free = self.free

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "free": free,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        free = d.pop("free")

        reason = d.pop("reason")

        set_admin_compute_server_comp_backups_body = cls(
            free=free,
            reason=reason,
        )

        return set_admin_compute_server_comp_backups_body
