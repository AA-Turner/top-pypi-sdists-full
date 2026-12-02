from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.admin_reseller_client_update_status import AdminResellerClientUpdateStatus

T = TypeVar("T", bound="AdminResellerClientUpdate")


@_attrs_define
class AdminResellerClientUpdate:
    """
    Attributes:
        status (AdminResellerClientUpdateStatus): `closed` is deliberately absent. Closing an org re-parents its
            clients, tears down its sites and forfeits wallet credit — a different, irreversible action with its own
            endpoint, which must not be one typo away from a suspension.
    """

    status: AdminResellerClientUpdateStatus

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = AdminResellerClientUpdateStatus(d.pop("status"))

        admin_reseller_client_update = cls(
            status=status,
        )

        return admin_reseller_client_update
