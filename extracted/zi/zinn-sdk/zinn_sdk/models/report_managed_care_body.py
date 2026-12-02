from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReportManagedCareBody")


@_attrs_define
class ReportManagedCareBody:
    """
    Attributes:
        os (str | Unset):
        kernel (str | Unset):
        pending_updates (int | Unset):
        pending_security (int | Unset):
        reboot_required (bool | Unset):
        last_patched_at (int | Unset): Unix seconds of the last unattended-upgrade run.
        packages (str | Unset): The packages that run changed, newline-separated.
    """

    os: str | Unset = UNSET
    kernel: str | Unset = UNSET
    pending_updates: int | Unset = UNSET
    pending_security: int | Unset = UNSET
    reboot_required: bool | Unset = UNSET
    last_patched_at: int | Unset = UNSET
    packages: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        os = self.os

        kernel = self.kernel

        pending_updates = self.pending_updates

        pending_security = self.pending_security

        reboot_required = self.reboot_required

        last_patched_at = self.last_patched_at

        packages = self.packages

        field_dict: dict[str, Any] = {}

        field_dict.update({})
        if os is not UNSET:
            field_dict["os"] = os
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
        if packages is not UNSET:
            field_dict["packages"] = packages

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        os = d.pop("os", UNSET)

        kernel = d.pop("kernel", UNSET)

        pending_updates = d.pop("pending_updates", UNSET)

        pending_security = d.pop("pending_security", UNSET)

        reboot_required = d.pop("reboot_required", UNSET)

        last_patched_at = d.pop("last_patched_at", UNSET)

        packages = d.pop("packages", UNSET)

        report_managed_care_body = cls(
            os=os,
            kernel=kernel,
            pending_updates=pending_updates,
            pending_security=pending_security,
            reboot_required=reboot_required,
            last_patched_at=last_patched_at,
            packages=packages,
        )

        return report_managed_care_body
