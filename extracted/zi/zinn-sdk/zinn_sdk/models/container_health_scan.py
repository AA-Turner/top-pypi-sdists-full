from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_security_report import ContainerSecurityReport


T = TypeVar("T", bound="ContainerHealthScan")


@_attrs_define
class ContainerHealthScan:
    """
    Attributes:
        queued (bool): True when a new scan was queued.
        security (ContainerSecurityReport):
    """

    queued: bool
    security: ContainerSecurityReport
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        queued = self.queued

        security = self.security.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "queued": queued,
                "security": security,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_security_report import ContainerSecurityReport  # noqa: PLC0415

        d = dict(src_dict)
        queued = d.pop("queued")

        security = ContainerSecurityReport.from_dict(d.pop("security"))

        container_health_scan = cls(
            queued=queued,
            security=security,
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
