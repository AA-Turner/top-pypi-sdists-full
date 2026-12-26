from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AttachContainerDatabaseBody")


@_attrs_define
class AttachContainerDatabaseBody:
    """
    Attributes:
        database_id (UUID):
        env_name (str | Unset): The secret's name in the app. Default: 'DATABASE_URL'.
    """

    database_id: UUID
    env_name: str | Unset = "DATABASE_URL"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        database_id = str(self.database_id)

        env_name = self.env_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "database_id": database_id,
            }
        )
        if env_name is not UNSET:
            field_dict["env_name"] = env_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        database_id = UUID(d.pop("database_id"))

        env_name = d.pop("env_name", UNSET)

        attach_container_database_body = cls(
            database_id=database_id,
            env_name=env_name,
        )

        attach_container_database_body.additional_properties = d
        return attach_container_database_body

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
