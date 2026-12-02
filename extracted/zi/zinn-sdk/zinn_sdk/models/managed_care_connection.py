from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.managed_care_connection_state import ManagedCareConnectionState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.managed_care_patch_run import ManagedCarePatchRun


T = TypeVar("T", bound="ManagedCareConnection")


@_attrs_define
class ManagedCareConnection:
    """SERVERCARE-r2 — is the machine connected, what is pending, what was patched when. Never carries installer output or
    the token.

        Attributes:
            state (ManagedCareConnectionState):
            patch_runs (list[ManagedCarePatchRun]):
            reason (str | Unset): A refusal-style code when `state` is `failed`.
            connected_at (datetime.datetime | None | Unset):
            last_report_at (datetime.datetime | None | Unset):
            os_name (str | Unset):
            kernel (str | Unset):
            pending_updates (int | Unset):
            pending_security (int | Unset):
            reboot_required (bool | Unset):
            last_patched_at (datetime.datetime | None | Unset):
    """

    state: ManagedCareConnectionState
    patch_runs: list[ManagedCarePatchRun]
    reason: str | Unset = UNSET
    connected_at: datetime.datetime | None | Unset = UNSET
    last_report_at: datetime.datetime | None | Unset = UNSET
    os_name: str | Unset = UNSET
    kernel: str | Unset = UNSET
    pending_updates: int | Unset = UNSET
    pending_security: int | Unset = UNSET
    reboot_required: bool | Unset = UNSET
    last_patched_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        patch_runs = []
        for patch_runs_item_data in self.patch_runs:
            patch_runs_item = patch_runs_item_data.to_dict()
            patch_runs.append(patch_runs_item)

        reason = self.reason

        connected_at: None | str | Unset
        if isinstance(self.connected_at, Unset):
            connected_at = UNSET
        elif isinstance(self.connected_at, datetime.datetime):
            connected_at = self.connected_at.isoformat()
        else:
            connected_at = self.connected_at

        last_report_at: None | str | Unset
        if isinstance(self.last_report_at, Unset):
            last_report_at = UNSET
        elif isinstance(self.last_report_at, datetime.datetime):
            last_report_at = self.last_report_at.isoformat()
        else:
            last_report_at = self.last_report_at

        os_name = self.os_name

        kernel = self.kernel

        pending_updates = self.pending_updates

        pending_security = self.pending_security

        reboot_required = self.reboot_required

        last_patched_at: None | str | Unset
        if isinstance(self.last_patched_at, Unset):
            last_patched_at = UNSET
        elif isinstance(self.last_patched_at, datetime.datetime):
            last_patched_at = self.last_patched_at.isoformat()
        else:
            last_patched_at = self.last_patched_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "state": state,
                "patch_runs": patch_runs,
            }
        )
        if reason is not UNSET:
            field_dict["reason"] = reason
        if connected_at is not UNSET:
            field_dict["connected_at"] = connected_at
        if last_report_at is not UNSET:
            field_dict["last_report_at"] = last_report_at
        if os_name is not UNSET:
            field_dict["os_name"] = os_name
        if kernel is not UNSET:
            field_dict["kernel"] = kernel
        if pending_updates is not UNSET:
            field_dict["pending_updates"] = pending_updates
        if pending_security is not UNSET:
            field_dict["pending_security"] = pending_security
        if reboot_required is not UNSET:
            field_dict["reboot_required"] = reboot_required
        if last_patched_at is not UNSET:
            field_dict["last_patched_at"] = last_patched_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.managed_care_patch_run import ManagedCarePatchRun  # noqa: PLC0415

        d = dict(src_dict)
        state = ManagedCareConnectionState(d.pop("state"))

        patch_runs = []
        _patch_runs = d.pop("patch_runs")
        for patch_runs_item_data in _patch_runs:
            patch_runs_item = ManagedCarePatchRun.from_dict(patch_runs_item_data)

            patch_runs.append(patch_runs_item)

        reason = d.pop("reason", UNSET)

        def _parse_connected_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                connected_at_type_0 = datetime.datetime.fromisoformat(data)

                return connected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        connected_at = _parse_connected_at(d.pop("connected_at", UNSET))

        def _parse_last_report_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_report_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_report_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_report_at = _parse_last_report_at(d.pop("last_report_at", UNSET))

        os_name = d.pop("os_name", UNSET)

        kernel = d.pop("kernel", UNSET)

        pending_updates = d.pop("pending_updates", UNSET)

        pending_security = d.pop("pending_security", UNSET)

        reboot_required = d.pop("reboot_required", UNSET)

        def _parse_last_patched_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_patched_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_patched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_patched_at = _parse_last_patched_at(d.pop("last_patched_at", UNSET))

        managed_care_connection = cls(
            state=state,
            patch_runs=patch_runs,
            reason=reason,
            connected_at=connected_at,
            last_report_at=last_report_at,
            os_name=os_name,
            kernel=kernel,
            pending_updates=pending_updates,
            pending_security=pending_security,
            reboot_required=reboot_required,
            last_patched_at=last_patched_at,
        )

        return managed_care_connection
