from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EgressCredentialWrite")


@_attrs_define
class EgressCredentialWrite:
    """A proxy provider account credential. Goes to Vault; never to a row, a response or a log.

    Attributes:
        vault_path (str): Must be under a prefix the engine's Vault policy grants — `platform/` or `orgs/`. Anything
            else is a 403 at runtime, so it is refused at write time. Example: platform/egress/proxies/squidproxies.
        username (str):
        password (str): Write-only. No endpoint returns it.
        vault_mount (str | Unset):  Default: 'secret'.
        apply_to_all (bool | Unset): Repoint every proxy row at this pointer in the same request. Default: False.
    """

    vault_path: str
    username: str
    password: str
    vault_mount: str | Unset = "secret"
    apply_to_all: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vault_path = self.vault_path

        username = self.username

        password = self.password

        vault_mount = self.vault_mount

        apply_to_all = self.apply_to_all

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vault_path": vault_path,
                "username": username,
                "password": password,
            }
        )
        if vault_mount is not UNSET:
            field_dict["vault_mount"] = vault_mount
        if apply_to_all is not UNSET:
            field_dict["apply_to_all"] = apply_to_all

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vault_path = d.pop("vault_path")

        username = d.pop("username")

        password = d.pop("password")

        vault_mount = d.pop("vault_mount", UNSET)

        apply_to_all = d.pop("apply_to_all", UNSET)

        egress_credential_write = cls(
            vault_path=vault_path,
            username=username,
            password=password,
            vault_mount=vault_mount,
            apply_to_all=apply_to_all,
        )

        egress_credential_write.additional_properties = d
        return egress_credential_write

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
