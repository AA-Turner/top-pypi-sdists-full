from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_app import ContainerApp


T = TypeVar("T", bound="ConnectContainerCloudflareResponse200")


@_attrs_define
class ConnectContainerCloudflareResponse200:
    """
    Attributes:
        hostname (str):
        zone (str):
        target (str):
        replaced (bool):
        proxy_after_certificate (bool):
        app (ContainerApp):
    """

    hostname: str
    zone: str
    target: str
    replaced: bool
    proxy_after_certificate: bool
    app: ContainerApp
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hostname = self.hostname

        zone = self.zone

        target = self.target

        replaced = self.replaced

        proxy_after_certificate = self.proxy_after_certificate

        app = self.app.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "hostname": hostname,
                "zone": zone,
                "target": target,
                "replaced": replaced,
                "proxy_after_certificate": proxy_after_certificate,
                "app": app,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app import ContainerApp  # noqa: PLC0415

        d = dict(src_dict)
        hostname = d.pop("hostname")

        zone = d.pop("zone")

        target = d.pop("target")

        replaced = d.pop("replaced")

        proxy_after_certificate = d.pop("proxy_after_certificate")

        app = ContainerApp.from_dict(d.pop("app"))

        connect_container_cloudflare_response_200 = cls(
            hostname=hostname,
            zone=zone,
            target=target,
            replaced=replaced,
            proxy_after_certificate=proxy_after_certificate,
            app=app,
        )

        connect_container_cloudflare_response_200.additional_properties = d
        return connect_container_cloudflare_response_200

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
