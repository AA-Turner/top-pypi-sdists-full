from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="RedeemConnectPanelLineResponse200Data")


@_attrs_define
class RedeemConnectPanelLineResponse200Data:
    """
    Attributes:
        server_id (UUID):
        login_user (str):
        public_key (str):
    """

    server_id: UUID
    login_user: str
    public_key: str

    def to_dict(self) -> dict[str, Any]:
        server_id = str(self.server_id)

        login_user = self.login_user

        public_key = self.public_key

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "server_id": server_id,
                "login_user": login_user,
                "public_key": public_key,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        server_id = UUID(d.pop("server_id"))

        login_user = d.pop("login_user")

        public_key = d.pop("public_key")

        redeem_connect_panel_line_response_200_data = cls(
            server_id=server_id,
            login_user=login_user,
            public_key=public_key,
        )

        return redeem_connect_panel_line_response_200_data
