from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="SetComputeServerRescueResponse200")


@_attrs_define
class SetComputeServerRescueResponse200:
    """
    Attributes:
        rescue_enabled (bool):
        restarted (bool):
        root_password (None | str): The rescue system's root password, shown once. `null` when off.
    """

    rescue_enabled: bool
    restarted: bool
    root_password: None | str

    def to_dict(self) -> dict[str, Any]:
        rescue_enabled = self.rescue_enabled

        restarted = self.restarted

        root_password: None | str
        root_password = self.root_password

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "rescue_enabled": rescue_enabled,
                "restarted": restarted,
                "root_password": root_password,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rescue_enabled = d.pop("rescue_enabled")

        restarted = d.pop("restarted")

        def _parse_root_password(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        root_password = _parse_root_password(d.pop("root_password"))

        set_compute_server_rescue_response_200 = cls(
            rescue_enabled=rescue_enabled,
            restarted=restarted,
            root_password=root_password,
        )

        return set_compute_server_rescue_response_200
