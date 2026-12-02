from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.external_backup_channel import ExternalBackupChannel
from ..types import UNSET, Unset

T = TypeVar("T", bound="ConnectExternalBackupRequest")


@_attrs_define
class ConnectExternalBackupRequest:
    """
    Attributes:
        channel (ExternalBackupChannel): How we reach a site we do not host. `connector` is the Zinn® Connector plugin
            (outbound-only, backup but no restore); `ssh` is SSH/SFTP, the only channel that can push a site back when the
            site itself is down.
        ssh_host (str | Unset): Required when `channel` is `ssh`.
        ssh_port (int | Unset):  Default: 22.
        ssh_username (str | Unset): Required when `channel` is `ssh`.
        remote_path (str | Unset): The document root, required when `channel` is `ssh`. Refused at configuration time
            rather than at 03:00 when the sweep runs.
        ssh_secret (str | Unset): The private key (PEM) or password. Written to our secret store and never returned.
            Omit it to keep the credential already stored.
        extra_paths (list[str] | Unset): `ssh` only. Extra folders to include in every backup: absolute paths, no `..`,
            never `/`. Omit it to keep the saved list. A folder the SSH user cannot read in full makes the backup fail with
            that folder named, never a backup that silently lacks it.
    """

    channel: ExternalBackupChannel
    ssh_host: str | Unset = UNSET
    ssh_port: int | Unset = 22
    ssh_username: str | Unset = UNSET
    remote_path: str | Unset = UNSET
    ssh_secret: str | Unset = UNSET
    extra_paths: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel = self.channel.value

        ssh_host = self.ssh_host

        ssh_port = self.ssh_port

        ssh_username = self.ssh_username

        remote_path = self.remote_path

        ssh_secret = self.ssh_secret

        extra_paths: list[str] | Unset = UNSET
        if not isinstance(self.extra_paths, Unset):
            extra_paths = self.extra_paths

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "channel": channel,
            }
        )
        if ssh_host is not UNSET:
            field_dict["ssh_host"] = ssh_host
        if ssh_port is not UNSET:
            field_dict["ssh_port"] = ssh_port
        if ssh_username is not UNSET:
            field_dict["ssh_username"] = ssh_username
        if remote_path is not UNSET:
            field_dict["remote_path"] = remote_path
        if ssh_secret is not UNSET:
            field_dict["ssh_secret"] = ssh_secret
        if extra_paths is not UNSET:
            field_dict["extra_paths"] = extra_paths

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        channel = ExternalBackupChannel(d.pop("channel"))

        ssh_host = d.pop("ssh_host", UNSET)

        ssh_port = d.pop("ssh_port", UNSET)

        ssh_username = d.pop("ssh_username", UNSET)

        remote_path = d.pop("remote_path", UNSET)

        ssh_secret = d.pop("ssh_secret", UNSET)

        extra_paths = cast(list[str], d.pop("extra_paths", UNSET))

        connect_external_backup_request = cls(
            channel=channel,
            ssh_host=ssh_host,
            ssh_port=ssh_port,
            ssh_username=ssh_username,
            remote_path=remote_path,
            ssh_secret=ssh_secret,
            extra_paths=extra_paths,
        )

        connect_external_backup_request.additional_properties = d
        return connect_external_backup_request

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
