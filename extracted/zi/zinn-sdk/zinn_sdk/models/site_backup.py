from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.backup_status import BackupStatus
from ..models.backup_trigger import BackupTrigger
from ..models.site_backup_kind import SiteBackupKind
from ..models.site_backup_malware_verdict import SiteBackupMalwareVerdict
from ..models.site_backup_restore_failure import SiteBackupRestoreFailure
from ..models.site_backup_restore_status import SiteBackupRestoreStatus
from ..models.site_backup_retention_tier import SiteBackupRetentionTier
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteBackup")


@_attrs_define
class SiteBackup:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (BackupStatus): `on_host` is a real, reportable state and not a transient: a hosting adapter that keeps
            backups inside its own control panel, or a platform with no object storage configured, ends there. Saying so is
            the point — a backup on the same host as the site is one host loss from gone.
        trigger (BackupTrigger): Who asked for the backup. `pre_deploy`, `pre_restore` and `pre_migration` are taken
            automatically immediately before that operation overwrites the site, and do not count against the on-demand
            allowance. `clone` is the copy `POST /v1/sites/{siteId}/clone` takes to build the new site from, and does not
            count against it either. `pre_change` is taken immediately before a WordPress tool that cannot be undone (search
            and replace, reinstall, push to live); it is stored off the server and restorable like any other backup.
            `hourly` is taken every hour for a site with the paid hourly-backups add-on and kept for 48 hours; it does not
            count against the allowance.
        size_bytes (int): The size object storage reported, re-read from the backend rather than carried from the host —
            a truncated upload that curl reports as success would otherwise be recorded at the host's size and only surface
            during a restore.
        restorable (bool): Whether this backup can be restored today. False for anything that is not stored offsite, and
            for a stored row with no object key.
        message (None | str): Why the backup failed, else null. Rendered to the customer verbatim.
        created_at (datetime.datetime):
        finished_at (datetime.datetime | None):
        expires_at (datetime.datetime | None): When retention will remove it. Recomputed from the org's **live**
            `backup_retention_days` on every prune, so an upgrade extends existing backups rather than holding the customer
            to last week's plan.
        kind (SiteBackupKind): Whether this archive carries the whole tree or only what changed since an earlier backup.

            ⛔ **This describes the ARCHIVE, never the restore.** Both kinds restore to a complete site: an incremental's
            manifest lists every path in the tree at that instant, so a customer picks a night and never assembles a chain.
            Do not present an incremental as offering less protection — it does not.

            ⭐ Render it alongside `file_count`, not alongside `size_bytes` on its own. A 41 MB full beside a 1 KB
            incremental invites exactly the wrong conclusion; the two rows may describe trees of identical size.
        file_count (int): Paths in the site's tree at the moment this backup was taken — the size of the **restore**,
            and the honest answer to *"how much of my site is in this?"* for both kinds. `0` on a backup taken before the
            platform recorded manifests, and on an adapter that cannot produce one.
        reused_bytes (int): Bytes this backup did not have to ship because an earlier one in its chain already holds
            them. `0` on a full.

            Measured on a real site the day this shipped: a night that changed **2 files** reused 136,518,848 bytes and
            shipped 1,132 — against a 41,344,028-byte full archive the platform would previously have taken, every night,
            for ever.
        links_kept (int | None): Symbolic links in the website's folder that this backup holds. `null` when they were
            not counted (an older backup, or a site on a server you connected yourself).
        links_skipped (int | None): Symbolic links left out of this backup because their name contains a character a
            backup cannot store, such as a line break. `null` when they were not counted.
        last_restored_at (datetime.datetime | None): When this backup was last restored FROM. ADR 0013 — an untested
            backup is not a backup, so the platform records that it was used.
        restore_status (SiteBackupRestoreStatus): The outcome of the latest restore FROM this backup. Blank means never
            restored (or restored before outcomes were recorded); `running` from the moment a restore is accepted;
            `succeeded` or `failed` once it settles. A retry that succeeds clears an earlier failure.
        restore_failure (SiteBackupRestoreFailure): Why the latest restore failed, as a class the panel explains, when
            `restore_status` is `failed`; blank otherwise. `refused` means the restore was refused before anything changed
            (the account is unpaid or closed, the site's plan ended, or another hold is open); the customer is also e-mailed
            the real reason and how to fix it (`site.restore_refused`). Never the driver's message, which goes to staff
            only.
        restore_finished_at (datetime.datetime | None): When the latest restore settled (succeeded or failed); null
            while running or never.
        made_elsewhere (bool): `true` when the archive was made on another platform with that platform's own tools.
            Restoring such an archive leaves out links that point outside the website's own folder.
        retention_tier (SiteBackupRetentionTier | Unset): Why this backup is kept past the daily window (owner D52):
            `weekly` or `monthly` when it is that copy, empty for an ordinary daily backup. Set the night the backup leaves
            the daily window; `monthly` wins when one backup is both. A weekly or monthly copy restores and downloads like
            any other backup.
        has_database (bool | None | Unset): Whether this archive carries a database dump that is **present and non-
            empty**. `null` means the channel did not report it — which is *not recorded*, never *no*.

            ⛔ A files-only archive is a supported outcome, not a failure: a static site, a plain-PHP site, or a host whose
            PHP forbids `mysqldump` all produce one on purpose. Render all three states as three different sentences. A
            zero-byte dump is the dangerous case — it imports successfully over a working database and leaves an empty site
            — which is why this means non-empty rather than merely present.
        source_bytes (int | Unset): Uncompressed bytes on the source when the archive was taken, as the source reported
            them. `0` means *not reported*.

            ⛔ Not `size_bytes`, which is the compressed object we re-read from storage and the only figure we can prove.
            This one exists because a transfer onto our hosting has no live source left to compare against, so it is the
            only thing an arrival can be asserted against.
        malware_verdict (SiteBackupMalwareVerdict | Unset): Result of the fresh malware scan taken after this backup
            finished. Empty means no scan has been recorded (older backups, or still running). Say "Malware scan at backup
            time", never "backup scanned": it is a scan of the site when the backup was taken.
        malware_found_count (int | Unset): Number of detections when `malware_verdict` is `found`, else 0.
        malware_scanned_at (datetime.datetime | None | Unset): When the post-backup scan finished; null if none.
    """

    id: UUID
    status: BackupStatus
    trigger: BackupTrigger
    size_bytes: int
    restorable: bool
    message: None | str
    created_at: datetime.datetime
    finished_at: datetime.datetime | None
    expires_at: datetime.datetime | None
    kind: SiteBackupKind
    file_count: int
    reused_bytes: int
    links_kept: int | None
    links_skipped: int | None
    last_restored_at: datetime.datetime | None
    restore_status: SiteBackupRestoreStatus
    restore_failure: SiteBackupRestoreFailure
    restore_finished_at: datetime.datetime | None
    made_elsewhere: bool
    retention_tier: SiteBackupRetentionTier | Unset = UNSET
    has_database: bool | None | Unset = UNSET
    source_bytes: int | Unset = UNSET
    malware_verdict: SiteBackupMalwareVerdict | Unset = UNSET
    malware_found_count: int | Unset = UNSET
    malware_scanned_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        trigger = self.trigger.value

        size_bytes = self.size_bytes

        restorable = self.restorable

        message: None | str
        message = self.message

        created_at = self.created_at.isoformat()

        finished_at: None | str
        if isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        expires_at: None | str
        if isinstance(self.expires_at, datetime.datetime):
            expires_at = self.expires_at.isoformat()
        else:
            expires_at = self.expires_at

        kind = self.kind.value

        file_count = self.file_count

        reused_bytes = self.reused_bytes

        links_kept: int | None
        links_kept = self.links_kept

        links_skipped: int | None
        links_skipped = self.links_skipped

        last_restored_at: None | str
        if isinstance(self.last_restored_at, datetime.datetime):
            last_restored_at = self.last_restored_at.isoformat()
        else:
            last_restored_at = self.last_restored_at

        restore_status = self.restore_status.value

        restore_failure = self.restore_failure.value

        restore_finished_at: None | str
        if isinstance(self.restore_finished_at, datetime.datetime):
            restore_finished_at = self.restore_finished_at.isoformat()
        else:
            restore_finished_at = self.restore_finished_at

        made_elsewhere = self.made_elsewhere

        retention_tier: str | Unset = UNSET
        if not isinstance(self.retention_tier, Unset):
            retention_tier = self.retention_tier.value

        has_database: bool | None | Unset
        if isinstance(self.has_database, Unset):
            has_database = UNSET
        else:
            has_database = self.has_database

        source_bytes = self.source_bytes

        malware_verdict: str | Unset = UNSET
        if not isinstance(self.malware_verdict, Unset):
            malware_verdict = self.malware_verdict.value

        malware_found_count = self.malware_found_count

        malware_scanned_at: None | str | Unset
        if isinstance(self.malware_scanned_at, Unset):
            malware_scanned_at = UNSET
        elif isinstance(self.malware_scanned_at, datetime.datetime):
            malware_scanned_at = self.malware_scanned_at.isoformat()
        else:
            malware_scanned_at = self.malware_scanned_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "trigger": trigger,
                "size_bytes": size_bytes,
                "restorable": restorable,
                "message": message,
                "created_at": created_at,
                "finished_at": finished_at,
                "expires_at": expires_at,
                "kind": kind,
                "file_count": file_count,
                "reused_bytes": reused_bytes,
                "links_kept": links_kept,
                "links_skipped": links_skipped,
                "last_restored_at": last_restored_at,
                "restore_status": restore_status,
                "restore_failure": restore_failure,
                "restore_finished_at": restore_finished_at,
                "made_elsewhere": made_elsewhere,
            }
        )
        if retention_tier is not UNSET:
            field_dict["retention_tier"] = retention_tier
        if has_database is not UNSET:
            field_dict["has_database"] = has_database
        if source_bytes is not UNSET:
            field_dict["source_bytes"] = source_bytes
        if malware_verdict is not UNSET:
            field_dict["malware_verdict"] = malware_verdict
        if malware_found_count is not UNSET:
            field_dict["malware_found_count"] = malware_found_count
        if malware_scanned_at is not UNSET:
            field_dict["malware_scanned_at"] = malware_scanned_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = BackupStatus(d.pop("status"))

        trigger = BackupTrigger(d.pop("trigger"))

        size_bytes = d.pop("size_bytes")

        restorable = d.pop("restorable")

        def _parse_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        message = _parse_message(d.pop("message"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        finished_at = _parse_finished_at(d.pop("finished_at"))

        def _parse_expires_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        expires_at = _parse_expires_at(d.pop("expires_at"))

        kind = SiteBackupKind(d.pop("kind"))

        file_count = d.pop("file_count")

        reused_bytes = d.pop("reused_bytes")

        def _parse_links_kept(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        links_kept = _parse_links_kept(d.pop("links_kept"))

        def _parse_links_skipped(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        links_skipped = _parse_links_skipped(d.pop("links_skipped"))

        def _parse_last_restored_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_restored_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_restored_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_restored_at = _parse_last_restored_at(d.pop("last_restored_at"))

        restore_status = SiteBackupRestoreStatus(d.pop("restore_status"))

        restore_failure = SiteBackupRestoreFailure(d.pop("restore_failure"))

        def _parse_restore_finished_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restore_finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return restore_finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        restore_finished_at = _parse_restore_finished_at(d.pop("restore_finished_at"))

        made_elsewhere = d.pop("made_elsewhere")

        _retention_tier = d.pop("retention_tier", UNSET)
        retention_tier: SiteBackupRetentionTier | Unset
        if isinstance(_retention_tier, Unset):
            retention_tier = UNSET
        else:
            retention_tier = SiteBackupRetentionTier(_retention_tier)

        def _parse_has_database(data: object) -> bool | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(bool | None | Unset, data)

        has_database = _parse_has_database(d.pop("has_database", UNSET))

        source_bytes = d.pop("source_bytes", UNSET)

        _malware_verdict = d.pop("malware_verdict", UNSET)
        malware_verdict: SiteBackupMalwareVerdict | Unset
        if isinstance(_malware_verdict, Unset):
            malware_verdict = UNSET
        else:
            malware_verdict = SiteBackupMalwareVerdict(_malware_verdict)

        malware_found_count = d.pop("malware_found_count", UNSET)

        def _parse_malware_scanned_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                malware_scanned_at_type_0 = datetime.datetime.fromisoformat(data)

                return malware_scanned_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        malware_scanned_at = _parse_malware_scanned_at(d.pop("malware_scanned_at", UNSET))

        site_backup = cls(
            id=id,
            status=status,
            trigger=trigger,
            size_bytes=size_bytes,
            restorable=restorable,
            message=message,
            created_at=created_at,
            finished_at=finished_at,
            expires_at=expires_at,
            kind=kind,
            file_count=file_count,
            reused_bytes=reused_bytes,
            links_kept=links_kept,
            links_skipped=links_skipped,
            last_restored_at=last_restored_at,
            restore_status=restore_status,
            restore_failure=restore_failure,
            restore_finished_at=restore_finished_at,
            made_elsewhere=made_elsewhere,
            retention_tier=retention_tier,
            has_database=has_database,
            source_bytes=source_bytes,
            malware_verdict=malware_verdict,
            malware_found_count=malware_found_count,
            malware_scanned_at=malware_scanned_at,
        )

        site_backup.additional_properties = d
        return site_backup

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
