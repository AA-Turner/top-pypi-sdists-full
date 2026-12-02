from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="RedeemConnectPanelLineBody")


@_attrs_define
class RedeemConnectPanelLineBody:
    """
    Attributes:
        token (str):
        os_id (str):
        os_version (str):
        login_user_exists (bool):
        host_key (str):
    """

    token: str
    os_id: str
    os_version: str
    login_user_exists: bool
    host_key: str

    def to_dict(self) -> dict[str, Any]:
        token = self.token

        os_id = self.os_id

        os_version = self.os_version

        login_user_exists = self.login_user_exists

        host_key = self.host_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "token": token,
                "os_id": os_id,
                "os_version": os_version,
                "login_user_exists": login_user_exists,
                "host_key": host_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        token = d.pop("token")

        os_id = d.pop("os_id")

        os_version = d.pop("os_version")

        login_user_exists = d.pop("login_user_exists")

        host_key = d.pop("host_key")

        redeem_connect_panel_line_body = cls(
            token=token,
            os_id=os_id,
            os_version=os_version,
            login_user_exists=login_user_exists,
            host_key=host_key,
        )

        return redeem_connect_panel_line_body
