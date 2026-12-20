from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_monitor_target_type_0_record_type import UptimeMonitorTargetType0RecordType

T = TypeVar("T", bound="UptimeMonitorTargetType0")


@_attrs_define
class UptimeMonitorTargetType0:
    """B, what a `port` or `dns` monitor checks; null for `http` and `heartbeat`.

    Attributes:
        host (str):
        port (int | None):
        record_type (UptimeMonitorTargetType0RecordType):
    """

    host: str
    port: int | None
    record_type: UptimeMonitorTargetType0RecordType
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        port: int | None
        port = self.port

        record_type = self.record_type.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "host": host,
                "port": port,
                "record_type": record_type,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        def _parse_port(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        port = _parse_port(d.pop("port"))

        record_type = UptimeMonitorTargetType0RecordType(d.pop("record_type"))

        uptime_monitor_target_type_0 = cls(
            host=host,
            port=port,
            record_type=record_type,
        )

        uptime_monitor_target_type_0.additional_properties = d
        return uptime_monitor_target_type_0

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
