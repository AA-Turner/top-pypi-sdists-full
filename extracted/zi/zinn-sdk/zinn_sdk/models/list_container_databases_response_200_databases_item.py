from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_container_databases_response_200_databases_item_engine import (
    ListContainerDatabasesResponse200DatabasesItemEngine,
)

T = TypeVar("T", bound="ListContainerDatabasesResponse200DatabasesItem")


@_attrs_define
class ListContainerDatabasesResponse200DatabasesItem:
    """
    Attributes:
        database_id (UUID):
        env_name (str): The secret in the app that holds the connection string.
        label (str):
        engine (ListContainerDatabasesResponse200DatabasesItemEngine):
        status (str):
        in_use (bool): Whether the app reads this database now. False when a database attached later under the same name
            replaced it.
    """

    database_id: UUID
    env_name: str
    label: str
    engine: ListContainerDatabasesResponse200DatabasesItemEngine
    status: str
    in_use: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        database_id = str(self.database_id)

        env_name = self.env_name

        label = self.label

        engine = self.engine.value

        status = self.status

        in_use = self.in_use

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "database_id": database_id,
                "env_name": env_name,
                "label": label,
                "engine": engine,
                "status": status,
                "in_use": in_use,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        database_id = UUID(d.pop("database_id"))

        env_name = d.pop("env_name")

        label = d.pop("label")

        engine = ListContainerDatabasesResponse200DatabasesItemEngine(d.pop("engine"))

        status = d.pop("status")

        in_use = d.pop("in_use")

        list_container_databases_response_200_databases_item = cls(
            database_id=database_id,
            env_name=env_name,
            label=label,
            engine=engine,
            status=status,
            in_use=in_use,
        )

        list_container_databases_response_200_databases_item.additional_properties = d
        return list_container_databases_response_200_databases_item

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
