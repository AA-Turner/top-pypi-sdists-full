from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_usage_meter import ContainerUsageMeter


T = TypeVar("T", bound="ContainerUsageMeters")


@_attrs_define
class ContainerUsageMeters:
    """
    Attributes:
        requests (ContainerUsageMeter):
        bytes_out (ContainerUsageMeter):
        deploys (ContainerUsageMeter):
        build_minutes (ContainerUsageMeter):
        storage_bytes (ContainerUsageMeter):
    """

    requests: ContainerUsageMeter
    bytes_out: ContainerUsageMeter
    deploys: ContainerUsageMeter
    build_minutes: ContainerUsageMeter
    storage_bytes: ContainerUsageMeter
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        requests = self.requests.to_dict()

        bytes_out = self.bytes_out.to_dict()

        deploys = self.deploys.to_dict()

        build_minutes = self.build_minutes.to_dict()

        storage_bytes = self.storage_bytes.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "requests": requests,
                "bytes_out": bytes_out,
                "deploys": deploys,
                "build_minutes": build_minutes,
                "storage_bytes": storage_bytes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_usage_meter import ContainerUsageMeter  # noqa: PLC0415

        d = dict(src_dict)
        requests = ContainerUsageMeter.from_dict(d.pop("requests"))

        bytes_out = ContainerUsageMeter.from_dict(d.pop("bytes_out"))

        deploys = ContainerUsageMeter.from_dict(d.pop("deploys"))

        build_minutes = ContainerUsageMeter.from_dict(d.pop("build_minutes"))

        storage_bytes = ContainerUsageMeter.from_dict(d.pop("storage_bytes"))

        container_usage_meters = cls(
            requests=requests,
            bytes_out=bytes_out,
            deploys=deploys,
            build_minutes=build_minutes,
            storage_bytes=storage_bytes,
        )

        container_usage_meters.additional_properties = d
        return container_usage_meters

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
