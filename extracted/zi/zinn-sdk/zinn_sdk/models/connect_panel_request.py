from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectPanelRequest")


@_attrs_define
class ConnectPanelRequest:
    """⛔ Either `api_key`, or `username` **and** `password`. An API key is preferred: it is scoped and can be revoked
    inside Plesk without changing the administrator's password, which the customer uses for everything else.

        Attributes:
            host (str):
            port (int | Unset):  Default: 8443.
            label (str | Unset):
            licence_id (None | Unset | UUID):
            verify_tls (bool | Unset):  Default: True.
            api_key (str | Unset): A Plesk API key. Stored in Vault, never in a row.
            username (str | Unset):
            password (str | Unset): The administrator's password. Stored in Vault, never in a row.
    """

    host: str
    port: int | Unset = 8443
    label: str | Unset = UNSET
    licence_id: None | Unset | UUID = UNSET
    verify_tls: bool | Unset = True
    api_key: str | Unset = UNSET
    username: str | Unset = UNSET
    password: str | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        host = self.host

        port = self.port

        label = self.label

        licence_id: None | str | Unset
        if isinstance(self.licence_id, Unset):
            licence_id = UNSET
        elif isinstance(self.licence_id, UUID):
            licence_id = str(self.licence_id)
        else:
            licence_id = self.licence_id

        verify_tls = self.verify_tls

        api_key = self.api_key

        username = self.username

        password = self.password

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "host": host,
            }
        )
        if port is not UNSET:
            field_dict["port"] = port
        if label is not UNSET:
            field_dict["label"] = label
        if licence_id is not UNSET:
            field_dict["licence_id"] = licence_id
        if verify_tls is not UNSET:
            field_dict["verify_tls"] = verify_tls
        if api_key is not UNSET:
            field_dict["api_key"] = api_key
        if username is not UNSET:
            field_dict["username"] = username
        if password is not UNSET:
            field_dict["password"] = password

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        host = d.pop("host")

        port = d.pop("port", UNSET)

        label = d.pop("label", UNSET)

        def _parse_licence_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                licence_id_type_1 = UUID(data)

                return licence_id_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        licence_id = _parse_licence_id(d.pop("licence_id", UNSET))

        verify_tls = d.pop("verify_tls", UNSET)

        api_key = d.pop("api_key", UNSET)

        username = d.pop("username", UNSET)

        password = d.pop("password", UNSET)

        connect_panel_request = cls(
            host=host,
            port=port,
            label=label,
            licence_id=licence_id,
            verify_tls=verify_tls,
            api_key=api_key,
            username=username,
            password=password,
        )

        return connect_panel_request
