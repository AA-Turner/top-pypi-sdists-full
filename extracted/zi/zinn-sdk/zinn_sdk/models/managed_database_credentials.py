from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.managed_database_credentials_engine import ManagedDatabaseCredentialsEngine

T = TypeVar("T", bound="ManagedDatabaseCredentials")


@_attrs_define
class ManagedDatabaseCredentials:
    """⛔ The only response on this surface containing a secret. Returned by a POST so it cannot land in browser history or
    proxy logs, and audit-logged on every call.

        Attributes:
            username (str):
            password (str):
            host (str):
            port (int):
            database_name (str):
            engine (ManagedDatabaseCredentialsEngine):
            dsn (str): A ready-to-use connection string **for this database's engine** — `postgresql://…?sslmode=verify-
                full` or `mysql://…?ssl-mode=VERIFY_IDENTITY`. Both spellings authenticate the server; the `require`/`REQUIRED`
                forms merely encrypt and are deliberately not used.
    """

    username: str
    password: str
    host: str
    port: int
    database_name: str
    engine: ManagedDatabaseCredentialsEngine
    dsn: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        username = self.username

        password = self.password

        host = self.host

        port = self.port

        database_name = self.database_name

        engine = self.engine.value

        dsn = self.dsn

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "username": username,
                "password": password,
                "host": host,
                "port": port,
                "database_name": database_name,
                "engine": engine,
                "dsn": dsn,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        username = d.pop("username")

        password = d.pop("password")

        host = d.pop("host")

        port = d.pop("port")

        database_name = d.pop("database_name")

        engine = ManagedDatabaseCredentialsEngine(d.pop("engine"))

        dsn = d.pop("dsn")

        managed_database_credentials = cls(
            username=username,
            password=password,
            host=host,
            port=port,
            database_name=database_name,
            engine=engine,
            dsn=dsn,
        )

        managed_database_credentials.additional_properties = d
        return managed_database_credentials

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
