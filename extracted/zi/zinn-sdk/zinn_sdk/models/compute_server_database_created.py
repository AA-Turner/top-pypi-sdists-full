from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerDatabaseCreated")


@_attrs_define
class ComputeServerDatabaseCreated:
    """The new database and its user. The password is in this answer only.

    Attributes:
        name (str):
        user (str):
        password (str): Generated once, never stored. Copy it now.
        host (str): Where the database answers from on the server (`localhost`).
    """

    name: str
    user: str
    password: str
    host: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        user = self.user

        password = self.password

        host = self.host

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "user": user,
                "password": password,
                "host": host,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        user = d.pop("user")

        password = d.pop("password")

        host = d.pop("host")

        compute_server_database_created = cls(
            name=name,
            user=user,
            password=password,
            host=host,
        )

        compute_server_database_created.additional_properties = d
        return compute_server_database_created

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
