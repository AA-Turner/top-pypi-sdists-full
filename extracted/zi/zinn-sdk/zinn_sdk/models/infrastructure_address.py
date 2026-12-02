from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.infrastructure_address_kind import InfrastructureAddressKind
from ..models.infrastructure_address_version import InfrastructureAddressVersion
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.infrastructure_address_labels import InfrastructureAddressLabels


T = TypeVar("T", bound="InfrastructureAddress")


@_attrs_define
class InfrastructureAddress:
    """One address we own, with enough context to know what is being allow-listed.

    Attributes:
        ip (str): IPv4 address or IPv6 prefix (Hetzner returns a /64).
        version (InfrastructureAddressVersion):
        hostname (str):
        kind (InfrastructureAddressKind):
        role (str): A sentence, not a code — the number alone means nothing to a human.
        egress (bool): Whether outbound third-party traffic can leave from this address. This is the set an allow-list
            needs, and it is not every address we own.
        private_ip (str | Unset):
        location (str | Unset):
        labels (InfrastructureAddressLabels | Unset):
    """

    ip: str
    version: InfrastructureAddressVersion
    hostname: str
    kind: InfrastructureAddressKind
    role: str
    egress: bool
    private_ip: str | Unset = UNSET
    location: str | Unset = UNSET
    labels: InfrastructureAddressLabels | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ip = self.ip

        version = self.version.value

        hostname = self.hostname

        kind = self.kind.value

        role = self.role

        egress = self.egress

        private_ip = self.private_ip

        location = self.location

        labels: dict[str, Any] | Unset = UNSET
        if not isinstance(self.labels, Unset):
            labels = self.labels.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ip": ip,
                "version": version,
                "hostname": hostname,
                "kind": kind,
                "role": role,
                "egress": egress,
            }
        )
        if private_ip is not UNSET:
            field_dict["private_ip"] = private_ip
        if location is not UNSET:
            field_dict["location"] = location
        if labels is not UNSET:
            field_dict["labels"] = labels

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.infrastructure_address_labels import InfrastructureAddressLabels  # noqa: PLC0415

        d = dict(src_dict)
        ip = d.pop("ip")

        version = InfrastructureAddressVersion(d.pop("version"))

        hostname = d.pop("hostname")

        kind = InfrastructureAddressKind(d.pop("kind"))

        role = d.pop("role")

        egress = d.pop("egress")

        private_ip = d.pop("private_ip", UNSET)

        location = d.pop("location", UNSET)

        _labels = d.pop("labels", UNSET)
        labels: InfrastructureAddressLabels | Unset
        if isinstance(_labels, Unset):
            labels = UNSET
        else:
            labels = InfrastructureAddressLabels.from_dict(_labels)

        infrastructure_address = cls(
            ip=ip,
            version=version,
            hostname=hostname,
            kind=kind,
            role=role,
            egress=egress,
            private_ip=private_ip,
            location=location,
            labels=labels,
        )

        infrastructure_address.additional_properties = d
        return infrastructure_address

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
