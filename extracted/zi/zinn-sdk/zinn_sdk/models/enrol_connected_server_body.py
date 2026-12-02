from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="EnrolConnectedServerBody")


@_attrs_define
class EnrolConnectedServerBody:
    """
    Attributes:
        token (str):
        os_id (str):
        os_version (str):
        os_name (str | Unset):
        hostname (str | Unset):
        kernel (str | Unset):
    """

    token: str
    os_id: str
    os_version: str
    os_name: str | Unset = UNSET
    hostname: str | Unset = UNSET
    kernel: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        os_id = self.os_id

        os_version = self.os_version

        os_name = self.os_name

        hostname = self.hostname

        kernel = self.kernel

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "token": token,
                "os_id": os_id,
                "os_version": os_version,
            }
        )
        if os_name is not UNSET:
            field_dict["os_name"] = os_name
        if hostname is not UNSET:
            field_dict["hostname"] = hostname
        if kernel is not UNSET:
            field_dict["kernel"] = kernel

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        token = d.pop("token")

        os_id = d.pop("os_id")

        os_version = d.pop("os_version")

        os_name = d.pop("os_name", UNSET)

        hostname = d.pop("hostname", UNSET)

        kernel = d.pop("kernel", UNSET)

        enrol_connected_server_body = cls(
            token=token,
            os_id=os_id,
            os_version=os_version,
            os_name=os_name,
            hostname=hostname,
            kernel=kernel,
        )

        return enrol_connected_server_body
