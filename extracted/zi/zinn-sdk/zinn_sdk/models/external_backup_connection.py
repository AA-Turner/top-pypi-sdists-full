from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.external_backup_channel import ExternalBackupChannel
from ..models.external_backup_connection_channel_type_1 import ExternalBackupConnectionChannelType1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.external_backup_data_path import ExternalBackupDataPath
    from ..models.external_backup_restore_test import ExternalBackupRestoreTest


T = TypeVar("T", bound="ExternalBackupConnection")


@_attrs_define
class ExternalBackupConnection:
    """The backup channel configured for an externally hosted site. Carries no credential, ever.

    Attributes:
        configured (bool): False when nobody has connected this site yet. The rest of the object is still present and
            empty — a screen must not have to tell "not set up" from "failed to load" by the absence of fields.
        channel (ExternalBackupChannel | ExternalBackupConnectionChannelType1): Empty string when `configured` is false.
        enabled (bool): A disabled connection is paused, not deleted — the set-up survives.
        can_restore (bool): Whether we can push a backup back down this channel. **False for `connector`**, and that is
            not a limitation to route around: a WordPress plugin cannot run inside a WordPress too broken to load, which is
            exactly the site being restored. Gate any restore button on this field rather than on `configured`.
        summary (str): One sentence stating what this connection can and cannot do, composed server-side so every
            surface says the same thing about the backup/restore asymmetry.
        ssh_host (str): Empty on a `connector` connection.
        ssh_port (int):
        ssh_username (str):
        remote_path (str): The site's document root — what we archive, and what we restore into.
        credential_present (bool): Whether a credential is stored in our secret store. The credential itself is never
            returned by any endpoint.
        last_verified_at (datetime.datetime | None): Null when the connection has never been checked.
        last_verified_ok (bool | None): Null means never checked, which is not the same as failing — the absence of a
            measurement is not a measurement.
        last_verify_detail (str):
        extra_paths (list[str]): Folders outside the document root the customer added to every backup (absolute paths).
            Empty on a connector connection.
        detected_data_paths (list[ExternalBackupDataPath]): Every folder outside the document root that the LAST backup
            carried: read from the application's own configuration (Moodle `dataroot`, Nextcloud/ownCloud `datadirectory`,
            Drupal `file_private_path`) or added by the customer. A restore writes back only to these folders and
            `extra_paths`.
        missing_data_paths (list[ExternalBackupDataPath]): Folders named by the application's configuration or the
            customer that did not exist at the last backup, so are NOT in it.
        restore_test (ExternalBackupRestoreTest | None): The newest weekly scratch restore test of this site's newest
            stored backup (docs/1354): the archive is restored into a throwaway folder on our side and checked, never
            touching the customer's server. `null` until the first test has run, and on an unconfigured site.
        job_token (None | str | Unset): Present **only** on the response to `PUT` with `channel: connector`, and only
            that once. The token the Zinn® Connector plugin presents when it asks for a backup job — paste it into the
            plugin's Backups tab ("Backup token"). We keep only its hash, so it cannot be read again: a lost token is
            replaced by connecting again, which also invalidates the old one. `null` on an `ssh` connection, and absent from
            `GET`.
    """

    configured: bool
    channel: ExternalBackupChannel | ExternalBackupConnectionChannelType1
    enabled: bool
    can_restore: bool
    summary: str
    ssh_host: str
    ssh_port: int
    ssh_username: str
    remote_path: str
    credential_present: bool
    last_verified_at: datetime.datetime | None
    last_verified_ok: bool | None
    last_verify_detail: str
    extra_paths: list[str]
    detected_data_paths: list[ExternalBackupDataPath]
    missing_data_paths: list[ExternalBackupDataPath]
    restore_test: ExternalBackupRestoreTest | None
    job_token: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.external_backup_restore_test import ExternalBackupRestoreTest  # noqa: PLC0415

        configured = self.configured

        channel: str
        if isinstance(self.channel, ExternalBackupChannel):
            channel = self.channel.value
        else:
            channel = self.channel.value

        enabled = self.enabled

        can_restore = self.can_restore

        summary = self.summary

        ssh_host = self.ssh_host

        ssh_port = self.ssh_port

        ssh_username = self.ssh_username

        remote_path = self.remote_path

        credential_present = self.credential_present

        last_verified_at: None | str
        if isinstance(self.last_verified_at, datetime.datetime):
            last_verified_at = self.last_verified_at.isoformat()
        else:
            last_verified_at = self.last_verified_at

        last_verified_ok: bool | None
        last_verified_ok = self.last_verified_ok

        last_verify_detail = self.last_verify_detail

        extra_paths = self.extra_paths

        detected_data_paths = []
        for detected_data_paths_item_data in self.detected_data_paths:
            detected_data_paths_item = detected_data_paths_item_data.to_dict()
            detected_data_paths.append(detected_data_paths_item)

        missing_data_paths = []
        for missing_data_paths_item_data in self.missing_data_paths:
            missing_data_paths_item = missing_data_paths_item_data.to_dict()
            missing_data_paths.append(missing_data_paths_item)

        restore_test: dict[str, Any] | None
        if isinstance(self.restore_test, ExternalBackupRestoreTest):
            restore_test = self.restore_test.to_dict()
        else:
            restore_test = self.restore_test

        job_token: None | str | Unset
        if isinstance(self.job_token, Unset):
            job_token = UNSET
        else:
            job_token = self.job_token

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "configured": configured,
                "channel": channel,
                "enabled": enabled,
                "can_restore": can_restore,
                "summary": summary,
                "ssh_host": ssh_host,
                "ssh_port": ssh_port,
                "ssh_username": ssh_username,
                "remote_path": remote_path,
                "credential_present": credential_present,
                "last_verified_at": last_verified_at,
                "last_verified_ok": last_verified_ok,
                "last_verify_detail": last_verify_detail,
                "extra_paths": extra_paths,
                "detected_data_paths": detected_data_paths,
                "missing_data_paths": missing_data_paths,
                "restore_test": restore_test,
            }
        )
        if job_token is not UNSET:
            field_dict["job_token"] = job_token

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.external_backup_data_path import ExternalBackupDataPath  # noqa: PLC0415
        from ..models.external_backup_restore_test import ExternalBackupRestoreTest  # noqa: PLC0415

        d = dict(src_dict)
        configured = d.pop("configured")

        def _parse_channel(data: object) -> ExternalBackupChannel | ExternalBackupConnectionChannelType1:
            try:
                if not isinstance(data, str):
                    raise TypeError()
                channel_type_0 = ExternalBackupChannel(data)

                return channel_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, str):
                raise TypeError()
            channel_type_1 = ExternalBackupConnectionChannelType1(data)

            return channel_type_1

        channel = _parse_channel(d.pop("channel"))

        enabled = d.pop("enabled")

        can_restore = d.pop("can_restore")

        summary = d.pop("summary")

        ssh_host = d.pop("ssh_host")

        ssh_port = d.pop("ssh_port")

        ssh_username = d.pop("ssh_username")

        remote_path = d.pop("remote_path")

        credential_present = d.pop("credential_present")

        def _parse_last_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_verified_at = _parse_last_verified_at(d.pop("last_verified_at"))

        def _parse_last_verified_ok(data: object) -> bool | None:
            if data is None:
                return data
            return cast(bool | None, data)

        last_verified_ok = _parse_last_verified_ok(d.pop("last_verified_ok"))

        last_verify_detail = d.pop("last_verify_detail")

        extra_paths = cast(list[str], d.pop("extra_paths"))

        detected_data_paths = []
        _detected_data_paths = d.pop("detected_data_paths")
        for detected_data_paths_item_data in _detected_data_paths:
            detected_data_paths_item = ExternalBackupDataPath.from_dict(detected_data_paths_item_data)

            detected_data_paths.append(detected_data_paths_item)

        missing_data_paths = []
        _missing_data_paths = d.pop("missing_data_paths")
        for missing_data_paths_item_data in _missing_data_paths:
            missing_data_paths_item = ExternalBackupDataPath.from_dict(missing_data_paths_item_data)

            missing_data_paths.append(missing_data_paths_item)

        def _parse_restore_test(data: object) -> ExternalBackupRestoreTest | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                restore_test_type_1 = ExternalBackupRestoreTest.from_dict(data)

                return restore_test_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(ExternalBackupRestoreTest | None, data)

        restore_test = _parse_restore_test(d.pop("restore_test"))

        def _parse_job_token(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        job_token = _parse_job_token(d.pop("job_token", UNSET))

        external_backup_connection = cls(
            configured=configured,
            channel=channel,
            enabled=enabled,
            can_restore=can_restore,
            summary=summary,
            ssh_host=ssh_host,
            ssh_port=ssh_port,
            ssh_username=ssh_username,
            remote_path=remote_path,
            credential_present=credential_present,
            last_verified_at=last_verified_at,
            last_verified_ok=last_verified_ok,
            last_verify_detail=last_verify_detail,
            extra_paths=extra_paths,
            detected_data_paths=detected_data_paths,
            missing_data_paths=missing_data_paths,
            restore_test=restore_test,
            job_token=job_token,
        )

        external_backup_connection.additional_properties = d
        return external_backup_connection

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
