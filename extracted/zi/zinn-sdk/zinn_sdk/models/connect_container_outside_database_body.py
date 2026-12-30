from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_outside_database_provider import ContainerOutsideDatabaseProvider
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectContainerOutsideDatabaseBody")


@_attrs_define
class ConnectContainerOutsideDatabaseBody:
    """
    Attributes:
        provider (ContainerOutsideDatabaseProvider):
        value (str): The connection address, or the text of a Firebase service account file.
        env_name (str | Unset): The variable your code reads. Left out, the usual name is used.
        replace_existing (bool | Unset):  Default: False.
    """

    provider: ContainerOutsideDatabaseProvider
    value: str
    env_name: str | Unset = UNSET
    replace_existing: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        value = self.value

        env_name = self.env_name

        replace_existing = self.replace_existing

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "value": value,
            }
        )
        if env_name is not UNSET:
            field_dict["env_name"] = env_name
        if replace_existing is not UNSET:
            field_dict["replace_existing"] = replace_existing

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = ContainerOutsideDatabaseProvider(d.pop("provider"))

        value = d.pop("value")

        env_name = d.pop("env_name", UNSET)

        replace_existing = d.pop("replace_existing", UNSET)

        connect_container_outside_database_body = cls(
            provider=provider,
            value=value,
            env_name=env_name,
            replace_existing=replace_existing,
        )

        connect_container_outside_database_body.additional_properties = d
        return connect_container_outside_database_body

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
