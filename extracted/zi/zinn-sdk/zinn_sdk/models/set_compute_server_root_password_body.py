from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetComputeServerRootPasswordBody")


@_attrs_define
class SetComputeServerRootPasswordBody:
    """
    Attributes:
        password (str): The new root password. At least 16 characters.
        confirm (str): The server's name, typed exactly.
    """

    password: str
    confirm: str

    def to_dict(self) -> dict[str, Any]:
        password = self.password

        confirm = self.confirm

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "password": password,
                "confirm": confirm,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        password = d.pop("password")

        confirm = d.pop("confirm")

        set_compute_server_root_password_body = cls(
            password=password,
            confirm=confirm,
        )

        return set_compute_server_root_password_body
