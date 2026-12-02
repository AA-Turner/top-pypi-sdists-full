from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EgressCredentialPointer")


@_attrs_define
class EgressCredentialPointer:
    """Where the credential now lives, and how many proxies use it. No secret.

    Attributes:
        vault_mount (str):
        vault_path (str):
        proxies_repointed (int):
        proxies_using (int):
    """

    vault_mount: str
    vault_path: str
    proxies_repointed: int
    proxies_using: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        vault_mount = self.vault_mount

        vault_path = self.vault_path

        proxies_repointed = self.proxies_repointed

        proxies_using = self.proxies_using

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "vault_mount": vault_mount,
                "vault_path": vault_path,
                "proxies_repointed": proxies_repointed,
                "proxies_using": proxies_using,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        vault_mount = d.pop("vault_mount")

        vault_path = d.pop("vault_path")

        proxies_repointed = d.pop("proxies_repointed")

        proxies_using = d.pop("proxies_using")

        egress_credential_pointer = cls(
            vault_mount=vault_mount,
            vault_path=vault_path,
            proxies_repointed=proxies_repointed,
            proxies_using=proxies_using,
        )

        egress_credential_pointer.additional_properties = d
        return egress_credential_pointer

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
