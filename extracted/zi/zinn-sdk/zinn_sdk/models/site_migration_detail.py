from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.migration_source import MigrationSource
from ..models.site_migration_safety_backup_state import SiteMigrationSafetyBackupState
from ..models.site_migration_status import SiteMigrationStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.migration_carried_cron_job import MigrationCarriedCronJob
    from ..models.migration_dns_plan import MigrationDnsPlan
    from ..models.migration_dns_record import MigrationDnsRecord
    from ..models.migration_estimate import MigrationEstimate
    from ..models.migration_report import MigrationReport
    from ..models.migration_rollback import MigrationRollback
    from ..models.site_migration_fit_shortfall_type_0 import SiteMigrationFitShortfallType0


T = TypeVar("T", bound="SiteMigrationDetail")


@_attrs_define
class SiteMigrationDetail:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source (MigrationSource): The kind of hosting the site is being pulled from. ⛔ `plesk` is offered so the refusal
            can be specific and actionable, **not** because it is supported: `pleskbackup` is reachable only through Plesk's
            admin-only CLI passthrough, so a customer-level login yields a complete inventory and no bytes at all. Sending
            it returns 422 with `plesk_needs_admin_credentials`, which tells the customer to ask their host for an admin
            login or buy Managed Migration.
        status (SiteMigrationStatus): `authenticating`, `inventorying` and `transferring` are separate states rather
            than one `running` because they fail for opposite reasons and the customer's next action differs: a failure
            while inventorying means the credentials or the panel are wrong and **nothing has moved**, while a failure while
            transferring means part of the estate is already here. `awaiting_cutover` means the website is live and mail is
            waiting for the customer to move their MX before the delta re-sync.
        include_mail (bool):
        files_total (int):
        files_done (int):
        databases_total (int):
        databases_done (int):
        mailboxes_total (int):
        mailboxes_done (int):
        items_failed (int): ⛔ Counted separately from the `*_done` fields, never folded into them. "We could not get it"
            reported as "done" makes the completion report a lie.
        bytes_transferred (int):
        warnings (list[str]): Machine warning codes the dashboard localises.
        created_at (datetime.datetime):
        dns_records (list[MigrationDnsRecord]):
        dns_plan (MigrationDnsPlan): The **dry run**: exactly what the cutover will do to the zone, before it does it.
            Computed by the same function the cutover publishes from, so it cannot drift from what actually happens.
        report (MigrationReport | None): What the customer is told about the migration, in their own language. `null`
            until the report step has run — which is a real state while files are still copying, and is **not** the same as
            a report whose narrative is empty because the assistant was unreachable. Folding those two would tell a customer
            whose migration finished ten minutes ago that it is still going.
        status_reason (str | Unset): A machine code the dashboard renders through its own catalogue — never an English
            sentence composed by the engine, which could be shown to none of the other 57 locales. When `status` is
            `failed`, the code says why the run stopped: `destination_out_of_space` (the site's disk allowance filled while
            restoring; change plan or free space), `insufficient_disk` / `insufficient_inodes` (refused before restoring
            because the move does not fit the plan; `fit_shortfall` names the plan that fits), `source_connection_lost` (the
            old host closed the connection; start again), `step_timed_out` (one step ran past its deadline; start again),
            `url_rewrite_incomplete` (ours; contact support), `destination_site_failed`, `nothing_transferred_to_apply`,
            `platform_cannot_apply_bundle`, the source refusal codes, or `workflow_error` (ours, unclassified). The full set
            and each code's next action is `FAILED_JOB_ACTIONS` in `engine/hosting/sitemigration/failure_class.py`.
        source_host (str | Unset): The hostname the estate is being pulled from. Host only: no port, no username, and
            never a secret.
        fit_shortfall (None | SiteMigrationFitShortfallType0 | Unset): Set only when the move was refused because the
            site's plan is too small for it (`status_reason` `insufficient_disk` or `insufficient_inodes`), checked before
            anything is written to the site. `null` on every other job.
        mail_synced_at (datetime.datetime | None | Unset): When the mail delta last ran. `null` and a timestamp are
            different states, and the cutover control reads this to tell them apart.
        dns_records_captured (int | Unset): How many records were read off the source's zone and will be published on
            cutover. ⛔ Counted separately from `dns_records_unsupported`, never as one total: "we captured 14 records" and
            "14 of your 17 records will be published" are different sentences and only the second is honest.
        dns_records_unsupported (int | Unset): Real records the source holds that our DNS editor cannot express (an
            `SSHFP`, a `TLSA`, an `MX` with no preference). Stored and listed on the detail endpoint rather than dropped —
            this is the customer's copy-by-hand list, and they get one chance at it before the old host is cancelled.
        dns_captured_at (datetime.datetime | None | Unset): When the source's zone was read. `null` means never
            attempted, which is NOT the same as attempted-and-the-panel-holds-no-zone; only the first is worth retrying.
        verified_at (datetime.datetime | None | Unset): When the migrated site was last fetched over HTTP and compared
            with the source. `null` means the destination has never been looked at.
        verification_code (str | Unset): A machine code the dashboard localises. Empty means the destination is serving
            the site as well as the source was. ⛔ The migration's own counters cannot answer this: they travel the path the
            migration repairs, so the vhost, the `:443` listener, the document root and the database credentials are all
            invisible to them.
        destination_status (int | Unset): The HTTP status the migrated site returned, fetched at its origin address with
            a `Host:` header — before cutover the customer's domain still resolves to the OLD host, so asking for it by name
            would measure the source and pass.
        source_status (int | Unset): The HTTP status the source returned. ⭐ Reported beside `destination_status` because
            the interesting failure is the PAIR: a destination 200 against a source 500 means we faithfully copied a broken
            site, while a destination 403 against a source 200 means we did not.
        replaces_existing (bool | Unset): Whether this migration landed on a site that already held a website. Stamped
            when the job is created and never recomputed: after the apply step the site is occupied *by the migration*, so a
            value derived at read time would answer "yes" about every migration ever run — and the rollback offer would then
            be made to customers who have no safety backup because they never needed one.
        safety_backup_state (SiteMigrationSafetyBackupState | Unset): What became of the backup taken immediately before
            the apply step replaced the site. ⛔ Five values rather than a boolean: *"there is no safety backup"* is one
            rendered sentence for four different facts and only `taken` is safe to act on. `unsupported` means this site's
            hosting cannot produce our archive at all, and the migration proceeded with the customer told in advance that
            there would be no way back; `failed` means the migration was **stopped** and the site was never touched.
        safety_backup_id (str | Unset): The `SiteBackup` id, or `""`. ⛔ Still reported after the archive has been pruned
            by retention, so a rollback can say *"that archive has expired"* rather than looking like a migration that never
            had one.
        rolled_back_at (datetime.datetime | None | Unset): When the customer put the site back. Set once — restoring the
            pre-migration archive over a site that is already the pre-migration archive can only lose work done since.
        resync_of (None | Unset | UUID): The finished move this one repeats ("Copy the latest changes from your old
            host"); `null` for an ordinary move.
        rollback (MigrationRollback | Unset): Whether this migration can be put back, and — when it cannot — why not. ⛔⛔
            `reason` travels with `available`, always. Six different facts render as the same absent button otherwise, and a
            customer looking at a migration that replaced their shop is owed the specific one.
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
        estimate (MigrationEstimate | None | Unset): How long this move should take and whether it is running long.
            `null` unless the move is running (pending through verifying), and `null` while too few finished moves have been
            measured.
        cron_carried (list[MigrationCarriedCronJob] | Unset): The scheduled tasks this move recreated on the site, as
            they are now. They are recreated switched OFF (the old host still runs the same lines until the domain moves);
            the customer switches each on under Scheduled tasks. What could not be carried was listed on the preview
            (`cron_jobs`) and is the `cron_not_carried` warning.
    """

    id: UUID
    site_id: UUID
    source: MigrationSource
    status: SiteMigrationStatus
    include_mail: bool
    files_total: int
    files_done: int
    databases_total: int
    databases_done: int
    mailboxes_total: int
    mailboxes_done: int
    items_failed: int
    bytes_transferred: int
    warnings: list[str]
    created_at: datetime.datetime
    dns_records: list[MigrationDnsRecord]
    dns_plan: MigrationDnsPlan
    report: MigrationReport | None
    status_reason: str | Unset = UNSET
    source_host: str | Unset = UNSET
    fit_shortfall: None | SiteMigrationFitShortfallType0 | Unset = UNSET
    mail_synced_at: datetime.datetime | None | Unset = UNSET
    dns_records_captured: int | Unset = UNSET
    dns_records_unsupported: int | Unset = UNSET
    dns_captured_at: datetime.datetime | None | Unset = UNSET
    verified_at: datetime.datetime | None | Unset = UNSET
    verification_code: str | Unset = UNSET
    destination_status: int | Unset = UNSET
    source_status: int | Unset = UNSET
    replaces_existing: bool | Unset = UNSET
    safety_backup_state: SiteMigrationSafetyBackupState | Unset = UNSET
    safety_backup_id: str | Unset = UNSET
    rolled_back_at: datetime.datetime | None | Unset = UNSET
    resync_of: None | Unset | UUID = UNSET
    rollback: MigrationRollback | Unset = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    estimate: MigrationEstimate | None | Unset = UNSET
    cron_carried: list[MigrationCarriedCronJob] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.migration_estimate import MigrationEstimate  # noqa: PLC0415
        from ..models.migration_report import MigrationReport  # noqa: PLC0415
        from ..models.site_migration_fit_shortfall_type_0 import SiteMigrationFitShortfallType0  # noqa: PLC0415

        id = str(self.id)

        site_id = str(self.site_id)

        source = self.source.value

        status = self.status.value

        include_mail = self.include_mail

        files_total = self.files_total

        files_done = self.files_done

        databases_total = self.databases_total

        databases_done = self.databases_done

        mailboxes_total = self.mailboxes_total

        mailboxes_done = self.mailboxes_done

        items_failed = self.items_failed

        bytes_transferred = self.bytes_transferred

        warnings = self.warnings

        created_at = self.created_at.isoformat()

        dns_records = []
        for dns_records_item_data in self.dns_records:
            dns_records_item = dns_records_item_data.to_dict()
            dns_records.append(dns_records_item)

        dns_plan = self.dns_plan.to_dict()

        report: dict[str, Any] | None
        if isinstance(self.report, MigrationReport):
            report = self.report.to_dict()
        else:
            report = self.report

        status_reason = self.status_reason

        source_host = self.source_host

        fit_shortfall: dict[str, Any] | None | Unset
        if isinstance(self.fit_shortfall, Unset):
            fit_shortfall = UNSET
        elif isinstance(self.fit_shortfall, SiteMigrationFitShortfallType0):
            fit_shortfall = self.fit_shortfall.to_dict()
        else:
            fit_shortfall = self.fit_shortfall

        mail_synced_at: None | str | Unset
        if isinstance(self.mail_synced_at, Unset):
            mail_synced_at = UNSET
        elif isinstance(self.mail_synced_at, datetime.datetime):
            mail_synced_at = self.mail_synced_at.isoformat()
        else:
            mail_synced_at = self.mail_synced_at

        dns_records_captured = self.dns_records_captured

        dns_records_unsupported = self.dns_records_unsupported

        dns_captured_at: None | str | Unset
        if isinstance(self.dns_captured_at, Unset):
            dns_captured_at = UNSET
        elif isinstance(self.dns_captured_at, datetime.datetime):
            dns_captured_at = self.dns_captured_at.isoformat()
        else:
            dns_captured_at = self.dns_captured_at

        verified_at: None | str | Unset
        if isinstance(self.verified_at, Unset):
            verified_at = UNSET
        elif isinstance(self.verified_at, datetime.datetime):
            verified_at = self.verified_at.isoformat()
        else:
            verified_at = self.verified_at

        verification_code = self.verification_code

        destination_status = self.destination_status

        source_status = self.source_status

        replaces_existing = self.replaces_existing

        safety_backup_state: str | Unset = UNSET
        if not isinstance(self.safety_backup_state, Unset):
            safety_backup_state = self.safety_backup_state.value

        safety_backup_id = self.safety_backup_id

        rolled_back_at: None | str | Unset
        if isinstance(self.rolled_back_at, Unset):
            rolled_back_at = UNSET
        elif isinstance(self.rolled_back_at, datetime.datetime):
            rolled_back_at = self.rolled_back_at.isoformat()
        else:
            rolled_back_at = self.rolled_back_at

        resync_of: None | str | Unset
        if isinstance(self.resync_of, Unset):
            resync_of = UNSET
        elif isinstance(self.resync_of, UUID):
            resync_of = str(self.resync_of)
        else:
            resync_of = self.resync_of

        rollback: dict[str, Any] | Unset = UNSET
        if not isinstance(self.rollback, Unset):
            rollback = self.rollback.to_dict()

        started_at: None | str | Unset
        if isinstance(self.started_at, Unset):
            started_at = UNSET
        elif isinstance(self.started_at, datetime.datetime):
            started_at = self.started_at.isoformat()
        else:
            started_at = self.started_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        estimate: dict[str, Any] | None | Unset
        if isinstance(self.estimate, Unset):
            estimate = UNSET
        elif isinstance(self.estimate, MigrationEstimate):
            estimate = self.estimate.to_dict()
        else:
            estimate = self.estimate

        cron_carried: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.cron_carried, Unset):
            cron_carried = []
            for cron_carried_item_data in self.cron_carried:
                cron_carried_item = cron_carried_item_data.to_dict()
                cron_carried.append(cron_carried_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "source": source,
                "status": status,
                "include_mail": include_mail,
                "files_total": files_total,
                "files_done": files_done,
                "databases_total": databases_total,
                "databases_done": databases_done,
                "mailboxes_total": mailboxes_total,
                "mailboxes_done": mailboxes_done,
                "items_failed": items_failed,
                "bytes_transferred": bytes_transferred,
                "warnings": warnings,
                "created_at": created_at,
                "dns_records": dns_records,
                "dns_plan": dns_plan,
                "report": report,
            }
        )
        if status_reason is not UNSET:
            field_dict["status_reason"] = status_reason
        if source_host is not UNSET:
            field_dict["source_host"] = source_host
        if fit_shortfall is not UNSET:
            field_dict["fit_shortfall"] = fit_shortfall
        if mail_synced_at is not UNSET:
            field_dict["mail_synced_at"] = mail_synced_at
        if dns_records_captured is not UNSET:
            field_dict["dns_records_captured"] = dns_records_captured
        if dns_records_unsupported is not UNSET:
            field_dict["dns_records_unsupported"] = dns_records_unsupported
        if dns_captured_at is not UNSET:
            field_dict["dns_captured_at"] = dns_captured_at
        if verified_at is not UNSET:
            field_dict["verified_at"] = verified_at
        if verification_code is not UNSET:
            field_dict["verification_code"] = verification_code
        if destination_status is not UNSET:
            field_dict["destination_status"] = destination_status
        if source_status is not UNSET:
            field_dict["source_status"] = source_status
        if replaces_existing is not UNSET:
            field_dict["replaces_existing"] = replaces_existing
        if safety_backup_state is not UNSET:
            field_dict["safety_backup_state"] = safety_backup_state
        if safety_backup_id is not UNSET:
            field_dict["safety_backup_id"] = safety_backup_id
        if rolled_back_at is not UNSET:
            field_dict["rolled_back_at"] = rolled_back_at
        if resync_of is not UNSET:
            field_dict["resync_of"] = resync_of
        if rollback is not UNSET:
            field_dict["rollback"] = rollback
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if estimate is not UNSET:
            field_dict["estimate"] = estimate
        if cron_carried is not UNSET:
            field_dict["cron_carried"] = cron_carried

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.migration_carried_cron_job import MigrationCarriedCronJob  # noqa: PLC0415
        from ..models.migration_dns_plan import MigrationDnsPlan  # noqa: PLC0415
        from ..models.migration_dns_record import MigrationDnsRecord  # noqa: PLC0415
        from ..models.migration_estimate import MigrationEstimate  # noqa: PLC0415
        from ..models.migration_report import MigrationReport  # noqa: PLC0415
        from ..models.migration_rollback import MigrationRollback  # noqa: PLC0415
        from ..models.site_migration_fit_shortfall_type_0 import SiteMigrationFitShortfallType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        source = MigrationSource(d.pop("source"))

        status = SiteMigrationStatus(d.pop("status"))

        include_mail = d.pop("include_mail")

        files_total = d.pop("files_total")

        files_done = d.pop("files_done")

        databases_total = d.pop("databases_total")

        databases_done = d.pop("databases_done")

        mailboxes_total = d.pop("mailboxes_total")

        mailboxes_done = d.pop("mailboxes_done")

        items_failed = d.pop("items_failed")

        bytes_transferred = d.pop("bytes_transferred")

        warnings = cast(list[str], d.pop("warnings"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        dns_records = []
        _dns_records = d.pop("dns_records")
        for dns_records_item_data in _dns_records:
            dns_records_item = MigrationDnsRecord.from_dict(dns_records_item_data)

            dns_records.append(dns_records_item)

        dns_plan = MigrationDnsPlan.from_dict(d.pop("dns_plan"))

        def _parse_report(data: object) -> MigrationReport | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                report_type_1 = MigrationReport.from_dict(data)

                return report_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MigrationReport | None, data)

        report = _parse_report(d.pop("report"))

        status_reason = d.pop("status_reason", UNSET)

        source_host = d.pop("source_host", UNSET)

        def _parse_fit_shortfall(data: object) -> None | SiteMigrationFitShortfallType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                fit_shortfall_type_0 = SiteMigrationFitShortfallType0.from_dict(data)

                return fit_shortfall_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteMigrationFitShortfallType0 | Unset, data)

        fit_shortfall = _parse_fit_shortfall(d.pop("fit_shortfall", UNSET))

        def _parse_mail_synced_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                mail_synced_at_type_0 = datetime.datetime.fromisoformat(data)

                return mail_synced_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        mail_synced_at = _parse_mail_synced_at(d.pop("mail_synced_at", UNSET))

        dns_records_captured = d.pop("dns_records_captured", UNSET)

        dns_records_unsupported = d.pop("dns_records_unsupported", UNSET)

        def _parse_dns_captured_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                dns_captured_at_type_0 = datetime.datetime.fromisoformat(data)

                return dns_captured_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        dns_captured_at = _parse_dns_captured_at(d.pop("dns_captured_at", UNSET))

        def _parse_verified_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        verified_at = _parse_verified_at(d.pop("verified_at", UNSET))

        verification_code = d.pop("verification_code", UNSET)

        destination_status = d.pop("destination_status", UNSET)

        source_status = d.pop("source_status", UNSET)

        replaces_existing = d.pop("replaces_existing", UNSET)

        _safety_backup_state = d.pop("safety_backup_state", UNSET)
        safety_backup_state: SiteMigrationSafetyBackupState | Unset
        if isinstance(_safety_backup_state, Unset):
            safety_backup_state = UNSET
        else:
            safety_backup_state = SiteMigrationSafetyBackupState(_safety_backup_state)

        safety_backup_id = d.pop("safety_backup_id", UNSET)

        def _parse_rolled_back_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                rolled_back_at_type_0 = datetime.datetime.fromisoformat(data)

                return rolled_back_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        rolled_back_at = _parse_rolled_back_at(d.pop("rolled_back_at", UNSET))

        def _parse_resync_of(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                resync_of_type_0 = UUID(data)

                return resync_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        resync_of = _parse_resync_of(d.pop("resync_of", UNSET))

        _rollback = d.pop("rollback", UNSET)
        rollback: MigrationRollback | Unset
        if isinstance(_rollback, Unset):
            rollback = UNSET
        else:
            rollback = MigrationRollback.from_dict(_rollback)

        def _parse_started_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                started_at_type_0 = datetime.datetime.fromisoformat(data)

                return started_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        started_at = _parse_started_at(d.pop("started_at", UNSET))

        def _parse_finished_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                finished_at_type_0 = datetime.datetime.fromisoformat(data)

                return finished_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        finished_at = _parse_finished_at(d.pop("finished_at", UNSET))

        def _parse_estimate(data: object) -> MigrationEstimate | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                estimate_type_1 = MigrationEstimate.from_dict(data)

                return estimate_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(MigrationEstimate | None | Unset, data)

        estimate = _parse_estimate(d.pop("estimate", UNSET))

        _cron_carried = d.pop("cron_carried", UNSET)
        cron_carried: list[MigrationCarriedCronJob] | Unset = UNSET
        if _cron_carried is not UNSET:
            cron_carried = []
            for cron_carried_item_data in _cron_carried:
                cron_carried_item = MigrationCarriedCronJob.from_dict(cron_carried_item_data)

                cron_carried.append(cron_carried_item)

        site_migration_detail = cls(
            id=id,
            site_id=site_id,
            source=source,
            status=status,
            include_mail=include_mail,
            files_total=files_total,
            files_done=files_done,
            databases_total=databases_total,
            databases_done=databases_done,
            mailboxes_total=mailboxes_total,
            mailboxes_done=mailboxes_done,
            items_failed=items_failed,
            bytes_transferred=bytes_transferred,
            warnings=warnings,
            created_at=created_at,
            dns_records=dns_records,
            dns_plan=dns_plan,
            report=report,
            status_reason=status_reason,
            source_host=source_host,
            fit_shortfall=fit_shortfall,
            mail_synced_at=mail_synced_at,
            dns_records_captured=dns_records_captured,
            dns_records_unsupported=dns_records_unsupported,
            dns_captured_at=dns_captured_at,
            verified_at=verified_at,
            verification_code=verification_code,
            destination_status=destination_status,
            source_status=source_status,
            replaces_existing=replaces_existing,
            safety_backup_state=safety_backup_state,
            safety_backup_id=safety_backup_id,
            rolled_back_at=rolled_back_at,
            resync_of=resync_of,
            rollback=rollback,
            started_at=started_at,
            finished_at=finished_at,
            estimate=estimate,
            cron_carried=cron_carried,
        )

        site_migration_detail.additional_properties = d
        return site_migration_detail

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
