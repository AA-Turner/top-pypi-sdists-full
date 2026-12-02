from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.egress_proxy_create_scheme import EgressProxyCreateScheme
from ..types import UNSET, Unset

T = TypeVar("T", bound="EgressProxyCreate")


@_attrs_define
class EgressProxyCreate:
    """
    Attributes:
        label (str):
        host (str):
        port (int):
        scheme (EgressProxyCreateScheme | Unset):  Default: EgressProxyCreateScheme.HTTP.
        enabled (bool | Unset):  Default: True.
        vault_mount (str | Unset):
        vault_path (str | Unset):
        replace_protected (bool | Unset): Exclude this row from automatic provider replacement. Default: False.
    """

    label: str
    host: str
    port: int
    scheme: EgressProxyCreateScheme | Unset = EgressProxyCreateScheme.HTTP
    enabled: bool | Unset = True
    vault_mount: str | Unset = UNSET
    vault_path: str | Unset = UNSET
    replace_protected: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        label = self.label

        host = self.host

        port = self.port

        scheme: str | Unset = UNSET
        if not isinstance(self.scheme, Unset):
            scheme = self.scheme.value

        enabled = self.enabled

        vault_mount = self.vault_mount

        vault_path = self.vault_path

        replace_protected = self.replace_protected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "label": label,
                "host": host,
                "port": port,
            }
        )
        if scheme is not UNSET:
            field_dict["scheme"] = scheme
        if enabled is not UNSET:
            field_dict["enabled"] = enabled
        if vault_mount is not UNSET:
            field_dict["vault_mount"] = vault_mount
        if vault_path is not UNSET:
            field_dict["vault_path"] = vault_path
        if replace_protected is not UNSET:
            field_dict["replace_protected"] = replace_protected

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        label = d.pop("label")

        host = d.pop("host")

        port = d.pop("port")

        _scheme = d.pop("scheme", UNSET)
        scheme: EgressProxyCreateScheme | Unset
        if isinstance(_scheme, Unset):
            scheme = UNSET
        else:
            scheme = EgressProxyCreateScheme(_scheme)

        enabled = d.pop("enabled", UNSET)

        vault_mount = d.pop("vault_mount", UNSET)

        vault_path = d.pop("vault_path", UNSET)

        replace_protected = d.pop("replace_protected", UNSET)

        egress_proxy_create = cls(
            label=label,
            host=host,
            port=port,
            scheme=scheme,
            enabled=enabled,
            vault_mount=vault_mount,
            vault_path=vault_path,
            replace_protected=replace_protected,
        )

        egress_proxy_create.additional_properties = d
        return egress_proxy_create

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
