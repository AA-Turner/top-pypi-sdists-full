from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_import_provider import ContainerImportProvider

T = TypeVar("T", bound="ContainerImportToken")


@_attrs_define
class ContainerImportToken:
    """
    Attributes:
        provider (ContainerImportProvider): The platform the project is imported from.
        token (str): The customer's access token for that platform. Used once, never stored.
    """

    provider: ContainerImportProvider
    token: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        provider = self.provider.value

        token = self.token

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "provider": provider,
                "token": token,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        provider = ContainerImportProvider(d.pop("provider"))

        token = d.pop("token")

        container_import_token = cls(
            provider=provider,
            token=token,
        )

        container_import_token.additional_properties = d
        return container_import_token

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
