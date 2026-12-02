from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.patch_status_host_kind import PatchStatusHostKind

if TYPE_CHECKING:
    from ..models.patch_status_host_extras import PatchStatusHostExtras


T = TypeVar("T", bound="PatchStatusHost")


@_attrs_define
class PatchStatusHost:
    """One machine as its own package manager, live patcher and updater described it. Nullable fields mean "could not
    read", never "nothing to do".

        Attributes:
            name (str):
            kind (PatchStatusHostKind):
            reachable (bool):
            os (str):
            package_manager (str): `dnf`, `zypper` or `apt`.
            kernel_running (str):
            kernel_installed (str):
            pending (int | None):
            security (int | None): Pending security updates. On a KernelCare host, kernel advisories are not counted here
                (they are live-patched); `extras.kernel_security` carries their count.
            reboot_required (bool | None):
            live_patch (str): `KernelCare`, `Canonical Livepatch` or `none`.
            live_patch_ok (bool | None):
            updater (str):
            updater_ok (bool | None):
            updater_detail (str):
            extras (PatchStatusHostExtras): Per-platform facts (LiteSpeed, Imunify, MariaDB, PHP versions, KernelCare+).
            problems (list[str]): Every problem in a sentence. Empty means every check passed.
            accepted (list[str]): Known and accepted states — a security update scheduled for tonight's 01:00-05:00Z window,
                an owner hold, a box due for deletion. Shown, never alerted.
    """

    name: str
    kind: PatchStatusHostKind
    reachable: bool
    os: str
    package_manager: str
    kernel_running: str
    kernel_installed: str
    pending: int | None
    security: int | None
    reboot_required: bool | None
    live_patch: str
    live_patch_ok: bool | None
    updater: str
    updater_ok: bool | None
    updater_detail: str
    extras: PatchStatusHostExtras
    problems: list[str]
    accepted: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind = self.kind.value

        reachable = self.reachable

        os = self.os

        package_manager = self.package_manager

        kernel_running = self.kernel_running

        kernel_installed = self.kernel_installed

        pending: int | None
        pending = self.pending

        security: int | None
        security = self.security

        reboot_required: bool | None
        reboot_required = self.reboot_required

        live_patch = self.live_patch

        live_patch_ok: bool | None
        live_patch_ok = self.live_patch_ok

        updater = self.updater

        updater_ok: bool | None
        updater_ok = self.updater_ok

        updater_detail = self.updater_detail

        extras = self.extras.to_dict()

        problems = self.problems

        accepted = self.accepted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "kind": kind,
                "reachable": reachable,
                "os": os,
                "package_manager": package_manager,
                "kernel_running": kernel_running,
                "kernel_installed": kernel_installed,
                "pending": pending,
                "security": security,
                "reboot_required": reboot_required,
                "live_patch": live_patch,
                "live_patch_ok": live_patch_ok,
                "updater": updater,
                "updater_ok": updater_ok,
                "updater_detail": updater_detail,
                "extras": extras,
                "problems": problems,
                "accepted": accepted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.patch_status_host_extras import PatchStatusHostExtras  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        kind = PatchStatusHostKind(d.pop("kind"))

        reachable = d.pop("reachable")

        os = d.pop("os")

        package_manager = d.pop("package_manager")

        kernel_running = d.pop("kernel_running")

        kernel_installed = d.pop("kernel_installed")

        def _parse_pending(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        pending = _parse_pending(d.pop("pending"))

        def _parse_security(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        security = _parse_security(d.pop("security"))

        def _parse_reboot_required(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        reboot_required = _parse_reboot_required(d.pop("reboot_required"))

        live_patch = d.pop("live_patch")

        def _parse_live_patch_ok(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        live_patch_ok = _parse_live_patch_ok(d.pop("live_patch_ok"))

        updater = d.pop("updater")

        def _parse_updater_ok(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        updater_ok = _parse_updater_ok(d.pop("updater_ok"))

        updater_detail = d.pop("updater_detail")

        extras = PatchStatusHostExtras.from_dict(d.pop("extras"))

        problems = cast(list[str], d.pop("problems"))

        accepted = cast(list[str], d.pop("accepted"))

        patch_status_host = cls(
            name=name,
            kind=kind,
            reachable=reachable,
            os=os,
            package_manager=package_manager,
            kernel_running=kernel_running,
            kernel_installed=kernel_installed,
            pending=pending,
            security=security,
            reboot_required=reboot_required,
            live_patch=live_patch,
            live_patch_ok=live_patch_ok,
            updater=updater,
            updater_ok=updater_ok,
            updater_detail=updater_detail,
            extras=extras,
            problems=problems,
            accepted=accepted,
        )

        patch_status_host.additional_properties = d
        return patch_status_host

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
