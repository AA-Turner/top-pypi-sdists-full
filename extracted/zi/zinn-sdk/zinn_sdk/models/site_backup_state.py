from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_backup import SiteBackup


T = TypeVar("T", bound="SiteBackupState")


@_attrs_define
class SiteBackupState:
    """
    Attributes:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        backups (list[SiteBackup]):
        can_backup (bool): False while a backup is in flight, when this site's hosting platform cannot take one at all,
            or when the site's on-demand allowance for the last 24 hours is spent.
        in_progress (bool):
        on_demand_backups (bool): Always true. On-demand backups are included on every plan (owner ruling 2026-08-10);
            what bounds them is `on_demand_limit` per rolling 24 hours, not the plan. Retained for compatibility with
            clients that read it.
        on_demand_limit (int): On-demand backups allowed per rolling 24 hours, per site.
        on_demand_used (int): On-demand backups taken in the last 24 hours. Failed attempts are not counted — the
            customer got nothing from them.
        on_demand_remaining (int): How many the customer may still take right now.
        on_demand_next_at (datetime.datetime | None): When the next on-demand slot opens, as the oldest counted backup
            ages out of the rolling window. Null whenever `on_demand_remaining` is above zero.
        daily_backups (bool): The plan's `daily_backups` entitlement — whether the nightly sweep selects this site.
        nightly_starts_when_paid (bool): True while the site's org is on a trial only (TRIALCUT, owner 2026-12-03). We
            do not run nightly backups for a trial; they start, with an immediate first backup, the moment the org moves to
            a paid plan. `daily_backups` is false while this is true.
        retention_days (int): The plan's `backup_retention_days` entitlement, clamped to the platform maximum.
        weekly_copies (int): Weekly copies this site's plan keeps on top of the daily backups (owner D52;
            `backup_weekly_copies`). Each lives one week longer per copy than a daily backup. 0 when the plan keeps none, or
            when the platform cannot honour them for this site.
        monthly_copies (int): Monthly copies this site's plan keeps (`backup_monthly_copies`; 12 = one per month for a
            year). 0 when the plan keeps none.
        offsite_enabled (bool): Whether object storage is configured. False means every backup stays on the worker host
            it was taken on.
        immutable (bool): Whether backup immutability is enforced **and proven recently**. True only when the platform's
            last reconciliation actually attempted to delete a canary object under the backup prefix and the storage backend
            *refused* — reading a lock rule back is not proof that it bites. It also goes false when that proof goes stale
            (older than the two-day verification SLA), because "it worked a fortnight ago" is not the claim
            `/features/backups` makes. A client may repeat the immutability promise to a customer exactly when this is true,
            and must not otherwise.
        immutable_days (int): How many days a written backup cannot be altered or deleted by anyone — us, a compromised
            site, or a stolen token. 30 by owner ruling (2026-08-12), matching sold retention; `0` alongside `immutable:
            true` would mean an indefinite lock. Meaningless while `immutable` is false.
        immutability_verified_at (datetime.datetime | None): When a delete was last actually attempted against the
            protected prefix and refused. ⛔ Not when the configuration was last read, and not when the reconciler last ran:
            a run that could not reach the storage backend deliberately leaves this untouched, so a broken credential can
            never look like a fresh, healthy check. Null when no verification has ever succeeded.
        immutability_reason (str): A stable machine identifier saying why immutability is not currently provable —
            `never_checked`, `no_rule`, `delete_succeeded`, `credential_missing`, `lock_api_unreachable`,
            `canary_write_failed`, `vendor_unsupported` — and empty when the last answer was clean. `lock_api_unreachable`
            means the storage vendor's lock API did not answer (a timeout or 5xx after retries), which is neither a bad
            credential nor a missing rule. Never a sentence: the client renders it as localised copy (§2.19). ⛔ The codes
            are not interchangeable — `delete_succeeded` means we asked and the guarantee does not hold, while
            `credential_missing` means we could not ask, and collapsing them renders a security incident and a broken
            credential identically.
        restore_drill_passed (bool): Whether the platform's weekly restore drill last **passed**, and recently enough to
            still mean something. The drill restores a real stored backup onto a platform-owned site and passes only when a
            canary planted in that site's live database immediately beforehand is **gone** afterwards — the archive predates
            the canary, so its absence is the only evidence that the data was genuinely replaced rather than that an API
            returned 200. Goes false when the last pass ages past the ten-day drill SLA, because `/features/backups` claims
            restores are exercised *regularly*. A client may repeat that claim exactly when this is true, and must not
            otherwise.
        restore_drill_at (datetime.datetime | None): When the last drill finished, whatever its outcome. Null when no
            drill has ever completed.
        restore_drill_reason (str): A stable machine identifier saying why restores are not currently proven —
            `never_drilled`, `no_drill_site`, `no_recent_backup`, `canary_unavailable`, `restore_failed`, `fence_refused`,
            `canary_survived`, `file_canary_survived`, `no_content`, `unverifiable`, `not_serving`, `serving_untestable`,
            `stale` — and empty when the last drill passed **and** that pass is still inside the SLA. ⛔ `stale` exists so
            that a pass which has aged out reports a cause rather than an empty string: `restore_drill_passed` is the
            *provable* half, so without it an aged pass would send `passed: false` with no reason, matching none of the
            codes above. Never a sentence: the client renders it as localised copy (§2.19). ⛔ The codes are not
            interchangeable. `canary_survived` means a restore reported success and changed nothing, which is a product
            defect; `file_canary_survived` means the database came back but a file planted in the document root before the
            restore was still there, so the site's files were not restored, also a product defect; `no_drill_site` means the
            platform has nothing it is allowed to drill, which is an operational gap; `unverifiable` means the restore ran
            and could not be checked; and `fence_refused` means the drill was aimed at a site it must not touch, which is
            the most serious of all of them and is a completely different investigation from `restore_failed`. Collapsing
            them would report every one as the same absence. ⛔ `not_serving` and `serving_untestable` are likewise NOT
            interchangeable, and the pair exists because every other code above is answered over `wp-cli`, which is the same
            channel a restore repairs through and therefore cannot see the vhost map, the `:443` listener, the origin
            certificate or the PHP handler. Both mean a visitor could not load the site over HTTPS after the drill; they
            differ in what that licenses you to conclude. `not_serving` means the site **did** serve immediately before the
            restore, so the restore broke it — a product defect. `serving_untestable` means it was already dark beforehand,
            so the drill could not exercise the serving path at all and nothing may be inferred about the restore, which is
            why it reports `unproven` rather than a failure.
        unsupported_reason (str | Unset): A stable machine identifier saying why this site's hosting platform cannot be
            backed up at all, or empty when it can. The client renders it as a localised sentence. Distinct from the
            allowance: this one no upgrade and no waiting will change.
    """

    site_id: UUID
    backups: list[SiteBackup]
    can_backup: bool
    in_progress: bool
    on_demand_backups: bool
    on_demand_limit: int
    on_demand_used: int
    on_demand_remaining: int
    on_demand_next_at: datetime.datetime | None
    daily_backups: bool
    nightly_starts_when_paid: bool
    retention_days: int
    weekly_copies: int
    monthly_copies: int
    offsite_enabled: bool
    immutable: bool
    immutable_days: int
    immutability_verified_at: datetime.datetime | None
    immutability_reason: str
    restore_drill_passed: bool
    restore_drill_at: datetime.datetime | None
    restore_drill_reason: str
    unsupported_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        backups = []
        for backups_item_data in self.backups:
            backups_item = backups_item_data.to_dict()
            backups.append(backups_item)

        can_backup = self.can_backup

        in_progress = self.in_progress

        on_demand_backups = self.on_demand_backups

        on_demand_limit = self.on_demand_limit

        on_demand_used = self.on_demand_used

        on_demand_remaining = self.on_demand_remaining

        on_demand_next_at: None | str
        if isinstance(self.on_demand_next_at, datetime.datetime):
            on_demand_next_at = self.on_demand_next_at.isoformat()
        else:
            on_demand_next_at = self.on_demand_next_at

        daily_backups = self.daily_backups

        nightly_starts_when_paid = self.nightly_starts_when_paid

        retention_days = self.retention_days

        weekly_copies = self.weekly_copies

        monthly_copies = self.monthly_copies

        offsite_enabled = self.offsite_enabled

        immutable = self.immutable

        immutable_days = self.immutable_days

        immutability_verified_at: None | str
        if isinstance(self.immutability_verified_at, datetime.datetime):
            immutability_verified_at = self.immutability_verified_at.isoformat()
        else:
            immutability_verified_at = self.immutability_verified_at

        immutability_reason = self.immutability_reason

        restore_drill_passed = self.restore_drill_passed

        restore_drill_at: None | str
        if isinstance(self.restore_drill_at, datetime.datetime):
            restore_drill_at = self.restore_drill_at.isoformat()
        else:
            restore_drill_at = self.restore_drill_at

        restore_drill_reason = self.restore_drill_reason

        unsupported_reason = self.unsupported_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "backups": backups,
                "can_backup": can_backup,
                "in_progress": in_progress,
                "on_demand_backups": on_demand_backups,
                "on_demand_limit": on_demand_limit,
                "on_demand_used": on_demand_used,
                "on_demand_remaining": on_demand_remaining,
                "on_demand_next_at": on_demand_next_at,
                "daily_backups": daily_backups,
                "nightly_starts_when_paid": nightly_starts_when_paid,
                "retention_days": retention_days,
                "weekly_copies": weekly_copies,
                "monthly_copies": monthly_copies,
                "offsite_enabled": offsite_enabled,
                "immutable": immutable,
                "immutable_days": immutable_days,
                "immutability_verified_at": immutability_verified_at,
                "immutability_reason": immutability_reason,
                "restore_drill_passed": restore_drill_passed,
                "restore_drill_at": restore_drill_at,
                "restore_drill_reason": restore_drill_reason,
            }
        )
        if unsupported_reason is not UNSET:
            field_dict["unsupported_reason"] = unsupported_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_backup import SiteBackup  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        backups = []
        _backups = d.pop("backups")
        for backups_item_data in _backups:
            backups_item = SiteBackup.from_dict(backups_item_data)

            backups.append(backups_item)

        can_backup = d.pop("can_backup")

        in_progress = d.pop("in_progress")

        on_demand_backups = d.pop("on_demand_backups")

        on_demand_limit = d.pop("on_demand_limit")

        on_demand_used = d.pop("on_demand_used")

        on_demand_remaining = d.pop("on_demand_remaining")

        def _parse_on_demand_next_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                on_demand_next_at_type_0 = datetime.datetime.fromisoformat(data)

                return on_demand_next_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        on_demand_next_at = _parse_on_demand_next_at(d.pop("on_demand_next_at"))

        daily_backups = d.pop("daily_backups")

        nightly_starts_when_paid = d.pop("nightly_starts_when_paid")

        retention_days = d.pop("retention_days")

        weekly_copies = d.pop("weekly_copies")

        monthly_copies = d.pop("monthly_copies")

        offsite_enabled = d.pop("offsite_enabled")

        immutable = d.pop("immutable")

        immutable_days = d.pop("immutable_days")

        def _parse_immutability_verified_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                immutability_verified_at_type_0 = datetime.datetime.fromisoformat(data)

                return immutability_verified_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        immutability_verified_at = _parse_immutability_verified_at(d.pop("immutability_verified_at"))

        immutability_reason = d.pop("immutability_reason")

        restore_drill_passed = d.pop("restore_drill_passed")

        def _parse_restore_drill_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restore_drill_at_type_0 = datetime.datetime.fromisoformat(data)

                return restore_drill_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        restore_drill_at = _parse_restore_drill_at(d.pop("restore_drill_at"))

        restore_drill_reason = d.pop("restore_drill_reason")

        unsupported_reason = d.pop("unsupported_reason", UNSET)

        site_backup_state = cls(
            site_id=site_id,
            backups=backups,
            can_backup=can_backup,
            in_progress=in_progress,
            on_demand_backups=on_demand_backups,
            on_demand_limit=on_demand_limit,
            on_demand_used=on_demand_used,
            on_demand_remaining=on_demand_remaining,
            on_demand_next_at=on_demand_next_at,
            daily_backups=daily_backups,
            nightly_starts_when_paid=nightly_starts_when_paid,
            retention_days=retention_days,
            weekly_copies=weekly_copies,
            monthly_copies=monthly_copies,
            offsite_enabled=offsite_enabled,
            immutable=immutable,
            immutable_days=immutable_days,
            immutability_verified_at=immutability_verified_at,
            immutability_reason=immutability_reason,
            restore_drill_passed=restore_drill_passed,
            restore_drill_at=restore_drill_at,
            restore_drill_reason=restore_drill_reason,
            unsupported_reason=unsupported_reason,
        )

        site_backup_state.additional_properties = d
        return site_backup_state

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
