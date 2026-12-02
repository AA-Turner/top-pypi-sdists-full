from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="FleetIpAllowlist")


@_attrs_define
class FleetIpAllowlist:
    """The SSH CIDR allow-list for one host. A PUT replaces the whole document and **enforces** it.

    ⭐ The engine writes a per-host Hetzner firewall named `<hostname>-allowlist`, applied to that server, holding one
    inbound TCP/22 rule with exactly these ranges (#1493). It is deliberately a **second** firewall: Terraform keeps
    owning `<hostname>-fw` and the static estate rules, so the row and the manifest never fight over one value (D400)
    and a `terraform apply` cannot revert an operator edit.

    ⛔ Enforced is not assumed. `synced_at` is stamped only when the provider reports the firewall exists **and** is
    attached to the server; a firewall applied to nothing enforces nothing and must not read as applied. `never_applied`
    and `sync_error` are what let a caller tell a saved-but-unenforced list from a live one — without them the two are
    the same array of strings, which is what this surface looked like for its whole life before #1493.

    ⚠️ It can grant but not necessarily revoke. Hetzner combines the rules of every firewall on a server, so removing a
    range here withdraws only what THIS firewall granted; if Terraform's static firewall lists it too, the address keeps
    access.

    It also does not govern the panels, despite the field's history: those are published through the Cloudflare Tunnel
    and gated by Access **identity**, so the caller's address is irrelevant to them. Only LiteSpeed WebAdmin's direct
    `:7080` route is IP-gated, and Terraform owns that rule too.

        Attributes:
            allowed_cidrs (list[str]):
            synced_at (datetime.datetime | None): When a host agent last projected this document onto a firewall; null if it
                never has.
            sync_error (str): Why the last apply failed, or empty. Today this is the agent's "no apply hook installed".
            never_applied (bool): A document exists and has never been applied. Deliberately the negative claim: we know for
                certain when something was not enforced, but a past `synced_at` cannot prove the firewall still matches today.
    """

    allowed_cidrs: list[str]
    synced_at: datetime.datetime | None
    sync_error: str
    never_applied: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        allowed_cidrs = self.allowed_cidrs

        synced_at: None | str
        if isinstance(self.synced_at, datetime.datetime):
            synced_at = self.synced_at.isoformat()
        else:
            synced_at = self.synced_at

        sync_error = self.sync_error

        never_applied = self.never_applied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "allowed_cidrs": allowed_cidrs,
                "synced_at": synced_at,
                "sync_error": sync_error,
                "never_applied": never_applied,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        allowed_cidrs = cast(list[str], d.pop("allowed_cidrs"))

        def _parse_synced_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        synced_at = _parse_synced_at(d.pop("synced_at"))

        sync_error = d.pop("sync_error")

        never_applied = d.pop("never_applied")

        fleet_ip_allowlist = cls(
            allowed_cidrs=allowed_cidrs,
            synced_at=synced_at,
            sync_error=sync_error,
            never_applied=never_applied,
        )

        fleet_ip_allowlist.additional_properties = d
        return fleet_ip_allowlist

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
