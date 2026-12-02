from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_managed_care_row_connection_state import AdminManagedCareRowConnectionState
from ..models.admin_managed_care_row_management_mode import AdminManagedCareRowManagementMode
from ..models.admin_managed_care_row_watch_state import AdminManagedCareRowWatchState

T = TypeVar("T", bound="AdminManagedCareRow")


@_attrs_define
class AdminManagedCareRow:
    """
    Attributes:
        server_id (UUID):
        org_id (UUID):
        name (str):
        management_mode (AdminManagedCareRowManagementMode):
        watch_state (AdminManagedCareRowWatchState):
        connection_state (AdminManagedCareRowConnectionState):
        reason (str):
        last_report_at (datetime.datetime | None):
        os_name (str):
        kernel (str):
        pending_updates (int):
        pending_security (int):
        reboot_required (bool):
        last_patched_at (datetime.datetime | None):
    """

    server_id: UUID
    org_id: UUID
    name: str
    management_mode: AdminManagedCareRowManagementMode
    watch_state: AdminManagedCareRowWatchState
    connection_state: AdminManagedCareRowConnectionState
    reason: str
    last_report_at: datetime.datetime | None
    os_name: str
    kernel: str
    pending_updates: int
    pending_security: int
    reboot_required: bool
    last_patched_at: datetime.datetime | None

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        org_id = str(self.org_id)

        name = self.name

        management_mode = self.management_mode.value

        watch_state = self.watch_state.value

        connection_state = self.connection_state.value

        reason = self.reason

        last_report_at: None | str
        if isinstance(self.last_report_at, datetime.datetime):
            last_report_at = self.last_report_at.isoformat()
        else:
            last_report_at = self.last_report_at

        os_name = self.os_name

        kernel = self.kernel

        pending_updates = self.pending_updates

        pending_security = self.pending_security

        reboot_required = self.reboot_required

        last_patched_at: None | str
        if isinstance(self.last_patched_at, datetime.datetime):
            last_patched_at = self.last_patched_at.isoformat()
        else:
            last_patched_at = self.last_patched_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "org_id": org_id,
                "name": name,
                "management_mode": management_mode,
                "watch_state": watch_state,
                "connection_state": connection_state,
                "reason": reason,
                "last_report_at": last_report_at,
                "os_name": os_name,
                "kernel": kernel,
                "pending_updates": pending_updates,
                "pending_security": pending_security,
                "reboot_required": reboot_required,
                "last_patched_at": last_patched_at,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        org_id = UUID(d.pop("org_id"))

        name = d.pop("name")

        management_mode = AdminManagedCareRowManagementMode(d.pop("management_mode"))

        watch_state = AdminManagedCareRowWatchState(d.pop("watch_state"))

        connection_state = AdminManagedCareRowConnectionState(d.pop("connection_state"))

        reason = d.pop("reason")

        def _parse_last_report_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_report_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_report_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_report_at = _parse_last_report_at(d.pop("last_report_at"))

        os_name = d.pop("os_name")

        kernel = d.pop("kernel")

        pending_updates = d.pop("pending_updates")

        pending_security = d.pop("pending_security")

        reboot_required = d.pop("reboot_required")

        def _parse_last_patched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_patched_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_patched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_patched_at = _parse_last_patched_at(d.pop("last_patched_at"))

        admin_managed_care_row = cls(
            server_id=server_id,
            org_id=org_id,
            name=name,
            management_mode=management_mode,
            watch_state=watch_state,
            connection_state=connection_state,
            reason=reason,
            last_report_at=last_report_at,
            os_name=os_name,
            kernel=kernel,
            pending_updates=pending_updates,
            pending_security=pending_security,
            reboot_required=reboot_required,
            last_patched_at=last_patched_at,
        )

        return admin_managed_care_row
