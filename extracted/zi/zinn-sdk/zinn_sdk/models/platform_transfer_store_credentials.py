from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformTransferStoreCredentials")


@_attrs_define
class PlatformTransferStoreCredentials:
    """Write-only. Stored in the secrets vault; never returned by any customer endpoint.

    Attributes:
        login (str | Unset):
        password (str | Unset):
        api_token (str | Unset):
        notes (str | Unset):
    """

    login: str | Unset = UNSET
    password: str | Unset = UNSET
    api_token: str | Unset = UNSET
    notes: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        login = self.login

        password = self.password

        api_token = self.api_token

        notes = self.notes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if login is not UNSET:
            field_dict["login"] = login
        if password is not UNSET:
            field_dict["password"] = password
        if api_token is not UNSET:
            field_dict["api_token"] = api_token
        if notes is not UNSET:
            field_dict["notes"] = notes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        login = d.pop("login", UNSET)

        password = d.pop("password", UNSET)

        api_token = d.pop("api_token", UNSET)

        notes = d.pop("notes", UNSET)

        platform_transfer_store_credentials = cls(
            login=login,
            password=password,
            api_token=api_token,
            notes=notes,
        )

        platform_transfer_store_credentials.additional_properties = d
        return platform_transfer_store_credentials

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
