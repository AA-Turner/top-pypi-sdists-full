from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_app import ContainerApp


T = TypeVar("T", bound="AttachContainerDatabaseResponse200")


@_attrs_define
class AttachContainerDatabaseResponse200:
    """
    Attributes:
        app (ContainerApp):
        database_id (UUID):
        env_name (str):
        allowed_addresses (list[str]): The app addresses now on the database's allow-list.
        replaced (bool): The name was in use; its earlier value is kept for a detach.
    """

    app: ContainerApp
    database_id: UUID
    env_name: str
    allowed_addresses: list[str]
    replaced: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app = self.app.to_dict()

        database_id = str(self.database_id)

        env_name = self.env_name

        allowed_addresses = self.allowed_addresses

        replaced = self.replaced

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app": app,
                "database_id": database_id,
                "env_name": env_name,
                "allowed_addresses": allowed_addresses,
                "replaced": replaced,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app import ContainerApp  # noqa: PLC0415

        d = dict(src_dict)
        app = ContainerApp.from_dict(d.pop("app"))

        database_id = UUID(d.pop("database_id"))

        env_name = d.pop("env_name")

        allowed_addresses = cast(list[str], d.pop("allowed_addresses"))

        replaced = d.pop("replaced")

        attach_container_database_response_200 = cls(
            app=app,
            database_id=database_id,
            env_name=env_name,
            allowed_addresses=allowed_addresses,
            replaced=replaced,
        )

        attach_container_database_response_200.additional_properties = d
        return attach_container_database_response_200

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
