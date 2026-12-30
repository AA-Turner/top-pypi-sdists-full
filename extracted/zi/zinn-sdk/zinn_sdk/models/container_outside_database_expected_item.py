from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_outside_database_provider import ContainerOutsideDatabaseProvider

T = TypeVar("T", bound="ContainerOutsideDatabaseExpectedItem")


@_attrs_define
class ContainerOutsideDatabaseExpectedItem:
    """
    Attributes:
        provider (ContainerOutsideDatabaseProvider):
        env_name (str):
        found_in (str): The package or file that names the database.
    """

    provider: ContainerOutsideDatabaseProvider
    env_name: str
    found_in: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        env_name = self.env_name

        found_in = self.found_in

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "env_name": env_name,
                "found_in": found_in,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = ContainerOutsideDatabaseProvider(d.pop("provider"))

        env_name = d.pop("env_name")

        found_in = d.pop("found_in")

        container_outside_database_expected_item = cls(
            provider=provider,
            env_name=env_name,
            found_in=found_in,
        )

        container_outside_database_expected_item.additional_properties = d
        return container_outside_database_expected_item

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
