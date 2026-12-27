from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.container_app import ContainerApp


T = TypeVar("T", bound="DetachContainerDatabaseResponse200")


@_attrs_define
class DetachContainerDatabaseResponse200:
    """
    Attributes:
        app (ContainerApp):
        database_id (UUID):
        env_names (list[str]): The names the database was attached under.
        restored_env_names (list[str]): Those of `env_names` that hold their earlier value again.
    """

    app: ContainerApp
    database_id: UUID
    env_names: list[str]
    restored_env_names: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        app = self.app.to_dict()

        database_id = str(self.database_id)

        env_names = self.env_names

        restored_env_names = self.restored_env_names

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "app": app,
                "database_id": database_id,
                "env_names": env_names,
                "restored_env_names": restored_env_names,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.container_app import ContainerApp  # noqa: PLC0415

        d = dict(src_dict)
        app = ContainerApp.from_dict(d.pop("app"))

        database_id = UUID(d.pop("database_id"))

        env_names = cast(list[str], d.pop("env_names"))

        restored_env_names = cast(list[str], d.pop("restored_env_names"))

        detach_container_database_response_200 = cls(
            app=app,
            database_id=database_id,
            env_names=env_names,
            restored_env_names=restored_env_names,
        )

        detach_container_database_response_200.additional_properties = d
        return detach_container_database_response_200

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
