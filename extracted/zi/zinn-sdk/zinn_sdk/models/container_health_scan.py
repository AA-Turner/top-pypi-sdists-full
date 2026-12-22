from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_code_report import ContainerCodeReport
    from ..models.container_malware_report import ContainerMalwareReport
    from ..models.container_runtime_report import ContainerRuntimeReport
    from ..models.container_security_report import ContainerSecurityReport


T = TypeVar("T", bound="ContainerHealthScan")


@_attrs_define
class ContainerHealthScan:
    """
    Attributes:
        queued (bool): True when a new scan was queued.
        security (ContainerSecurityReport):
        code (ContainerCodeReport):
        runtime (ContainerRuntimeReport):
        malware (ContainerMalwareReport): A ClamAV scan of the live release's image, run off the app's pod with
            signatures updated in the same run. Fails closed: `clean` only when a scan with signatures under 24 hours old
            finished and found nothing; anything else is `error`.
    """

    queued: bool
    security: ContainerSecurityReport
    code: ContainerCodeReport
    runtime: ContainerRuntimeReport
    malware: ContainerMalwareReport
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        queued = self.queued

        security = self.security.to_dict()

        code = self.code.to_dict()

        runtime = self.runtime.to_dict()

        malware = self.malware.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "queued": queued,
                "security": security,
                "code": code,
                "runtime": runtime,
                "malware": malware,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_code_report import ContainerCodeReport  # noqa: PLC0415
        from ..models.container_malware_report import ContainerMalwareReport  # noqa: PLC0415
        from ..models.container_runtime_report import ContainerRuntimeReport  # noqa: PLC0415
        from ..models.container_security_report import ContainerSecurityReport  # noqa: PLC0415

        d = dict(src_dict)
        queued = d.pop("queued")

        security = ContainerSecurityReport.from_dict(d.pop("security"))

        code = ContainerCodeReport.from_dict(d.pop("code"))

        runtime = ContainerRuntimeReport.from_dict(d.pop("runtime"))

        malware = ContainerMalwareReport.from_dict(d.pop("malware"))

        container_health_scan = cls(
            queued=queued,
            security=security,
            code=code,
            runtime=runtime,
            malware=malware,
        )

        container_health_scan.additional_properties = d
        return container_health_scan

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
