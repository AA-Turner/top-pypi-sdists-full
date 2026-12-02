from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AllowComputeServerConsoleIpBody")


@_attrs_define
class AllowComputeServerConsoleIpBody:
    """
    Attributes:
        ip (str): The public address that should be allowed to connect.
    """

    ip: str

    def to_dict(self) -> dict[str, Any]:
        ip = self.ip

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "ip": ip,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ip = d.pop("ip")

        allow_compute_server_console_ip_body = cls(
            ip=ip,
        )

        return allow_compute_server_console_ip_body
