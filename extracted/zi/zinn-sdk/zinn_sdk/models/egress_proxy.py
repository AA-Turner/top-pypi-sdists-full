from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.egress_proxy_scheme import EgressProxyScheme
from ..models.egress_proxy_status import EgressProxyStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="EgressProxy")


@_attrs_define
class EgressProxy:
    """One proxy in the outbound rotation, with health. Never a credential (Vault pointer only).

    Attributes:
        id (UUID):
        label (str):
        scheme (EgressProxyScheme):
        host (str):
        port (int):
        enabled (bool):
        status (EgressProxyStatus): Proxy health — degraded after a failure, dead once the picker drops it.
        failure_count (int):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        owned (bool | Unset): An address WE own (a Hetzner Primary IP on our own proxy box), never a provider's. Only an
            owned proxy may be pinned for a vendor that allow-lists our source address (Namecheap, NameSilo, Plesk SSO,
            Openprovider); a PUT pinning one of them to a non-owned proxy is refused with 409. Owned proxies never join the
            rotating pool. Set by operators in the engine, not through this API.
        last_error (str | Unset):
        last_checked_at (datetime.datetime | None | Unset):
        vault_mount (str | Unset): Vault mount of the credential bundle (blank if unauthenticated).
        vault_path (str | Unset): Vault path of the credential bundle (blank if unauthenticated).
        provider (str | Unset): Registered proxy provider that owns this row (`webshare`), blank for a manually added
            proxy. Provider rows are created, updated, replaced and retired only by the provider sync.
        provider_ref (str | Unset): The provider's own id for this proxy (blank for a manual row).
        replacement_requested_at (datetime.datetime | None | Unset): When the sync asked the provider to replace this
            dead proxy (null if never).
        replace_protected (bool | Unset): When true the provider sync never requests a replacement for this row (a
            deliberately kept standby).
        observed_exit_ip (str | Unset): The exit address last observed through this proxy (blank until probed).
    """

    id: UUID
    label: str
    scheme: EgressProxyScheme
    host: str
    port: int
    enabled: bool
    status: EgressProxyStatus
    failure_count: int
    created_at: datetime.datetime
    updated_at: datetime.datetime
    owned: bool | Unset = UNSET
    last_error: str | Unset = UNSET
    last_checked_at: datetime.datetime | None | Unset = UNSET
    vault_mount: str | Unset = UNSET
    vault_path: str | Unset = UNSET
    provider: str | Unset = UNSET
    provider_ref: str | Unset = UNSET
    replacement_requested_at: datetime.datetime | None | Unset = UNSET
    replace_protected: bool | Unset = UNSET
    observed_exit_ip: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        label = self.label

        scheme = self.scheme.value

        host = self.host

        port = self.port

        enabled = self.enabled

        status = self.status.value

        failure_count = self.failure_count

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        owned = self.owned

        last_error = self.last_error

        last_checked_at: None | str | Unset
        if isinstance(self.last_checked_at, Unset):
            last_checked_at = UNSET
        elif isinstance(self.last_checked_at, datetime.datetime):
            last_checked_at = self.last_checked_at.isoformat()
        else:
            last_checked_at = self.last_checked_at

        vault_mount = self.vault_mount

        vault_path = self.vault_path

        provider = self.provider

        provider_ref = self.provider_ref

        replacement_requested_at: None | str | Unset
        if isinstance(self.replacement_requested_at, Unset):
            replacement_requested_at = UNSET
        elif isinstance(self.replacement_requested_at, datetime.datetime):
            replacement_requested_at = self.replacement_requested_at.isoformat()
        else:
            replacement_requested_at = self.replacement_requested_at

        replace_protected = self.replace_protected

        observed_exit_ip = self.observed_exit_ip

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "label": label,
                "scheme": scheme,
                "host": host,
                "port": port,
                "enabled": enabled,
                "status": status,
                "failure_count": failure_count,
                "created_at": created_at,
                "updated_at": updated_at,
            }
        )
        if owned is not UNSET:
            field_dict["owned"] = owned
        if last_error is not UNSET:
            field_dict["last_error"] = last_error
        if last_checked_at is not UNSET:
            field_dict["last_checked_at"] = last_checked_at
        if vault_mount is not UNSET:
            field_dict["vault_mount"] = vault_mount
        if vault_path is not UNSET:
            field_dict["vault_path"] = vault_path
        if provider is not UNSET:
            field_dict["provider"] = provider
        if provider_ref is not UNSET:
            field_dict["provider_ref"] = provider_ref
        if replacement_requested_at is not UNSET:
            field_dict["replacement_requested_at"] = replacement_requested_at
        if replace_protected is not UNSET:
            field_dict["replace_protected"] = replace_protected
        if observed_exit_ip is not UNSET:
            field_dict["observed_exit_ip"] = observed_exit_ip

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        label = d.pop("label")

        scheme = EgressProxyScheme(d.pop("scheme"))

        host = d.pop("host")

        port = d.pop("port")

        enabled = d.pop("enabled")

        status = EgressProxyStatus(d.pop("status"))

        failure_count = d.pop("failure_count")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        owned = d.pop("owned", UNSET)

        last_error = d.pop("last_error", UNSET)

        def _parse_last_checked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        last_checked_at = _parse_last_checked_at(d.pop("last_checked_at", UNSET))

        vault_mount = d.pop("vault_mount", UNSET)

        vault_path = d.pop("vault_path", UNSET)

        provider = d.pop("provider", UNSET)

        provider_ref = d.pop("provider_ref", UNSET)

        def _parse_replacement_requested_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replacement_requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return replacement_requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        replacement_requested_at = _parse_replacement_requested_at(d.pop("replacement_requested_at", UNSET))

        replace_protected = d.pop("replace_protected", UNSET)

        observed_exit_ip = d.pop("observed_exit_ip", UNSET)

        egress_proxy = cls(
            id=id,
            label=label,
            scheme=scheme,
            host=host,
            port=port,
            enabled=enabled,
            status=status,
            failure_count=failure_count,
            created_at=created_at,
            updated_at=updated_at,
            owned=owned,
            last_error=last_error,
            last_checked_at=last_checked_at,
            vault_mount=vault_mount,
            vault_path=vault_path,
            provider=provider,
            provider_ref=provider_ref,
            replacement_requested_at=replacement_requested_at,
            replace_protected=replace_protected,
            observed_exit_ip=observed_exit_ip,
        )

        egress_proxy.additional_properties = d
        return egress_proxy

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
