from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.external_site_backup_channel import ExternalSiteBackupChannel

T = TypeVar("T", bound="ExternalSiteBackup")


@_attrs_define
class ExternalSiteBackup:
    """Whether we can back this site up, and whether we can put it back. Served on the list so a screen showing a
    customer's whole external estate makes one request rather than one per row.

        Attributes:
            configured (bool): Whether a backup channel has been set up for this site at all.
            channel (ExternalSiteBackupChannel): How we reach it. Empty when nothing is configured.
            enabled (bool):
            can_restore (bool): Whether a restore can be **pushed back** down this channel. `false` for `connector`, and
                that is a product fact rather than a missing feature: a WordPress plugin cannot run inside a WordPress too
                broken to load, which is precisely the site somebody is restoring. Gate any restore affordance on this, never on
                `configured`.
    """

    configured: bool
    channel: ExternalSiteBackupChannel
    enabled: bool
    can_restore: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        configured = self.configured

        channel = self.channel.value

        enabled = self.enabled

        can_restore = self.can_restore

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "channel": channel,
                "enabled": enabled,
                "can_restore": can_restore,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        configured = d.pop("configured")

        channel = ExternalSiteBackupChannel(d.pop("channel"))

        enabled = d.pop("enabled")

        can_restore = d.pop("can_restore")

        external_site_backup = cls(
            configured=configured,
            channel=channel,
            enabled=enabled,
            can_restore=can_restore,
        )

        external_site_backup.additional_properties = d
        return external_site_backup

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
