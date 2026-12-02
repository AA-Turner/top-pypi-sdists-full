from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_integrity_finding_kind import SiteIntegrityFindingKind
from ..models.site_integrity_finding_repair_reason import SiteIntegrityFindingRepairReason
from ..models.site_integrity_finding_state import SiteIntegrityFindingState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_integrity_finding_deep_clean_type_0 import SiteIntegrityFindingDeepCleanType0
    from ..models.site_integrity_finding_pre_repair_backup_type_0 import SiteIntegrityFindingPreRepairBackupType0


T = TypeVar("T", bound="SiteIntegrityFinding")


@_attrs_define
class SiteIntegrityFinding:
    """
    Attributes:
        id (UUID):
        kind (SiteIntegrityFindingKind): core_modified, core_missing, core_extra and address come from the hourly core
            check (docs/1027 §6); malware_file, rogue_admin, injected_content and attacker_persistence from the daily
            intrusion deep check, V1's detectors (docs/1142).
        state (SiteIntegrityFindingState):
        first_seen_at (datetime.datetime):
        last_seen_at (datetime.datetime):
        version (str | Unset): The WordPress version the core files were compared with.
        files (list[str] | Unset): Up to 50 lines of what was found: core file paths relative to the site's public
            folder; for malware_file "path (what it is)"; for the database kinds the finding in words (e.g. an
            administrator's login and why).
        count (int | Unset): Every file found (the list shows at most 50).
        home (str | Unset):
        siteurl (str | Unset):
        repaired_at (datetime.datetime | None | Unset):
        repair_note (str | Unset): Staff's free-text note in English; customer surfaces show repair_reason instead.
        repair_reason (SiteIntegrityFindingRepairReason | Unset): Why an automatic repair did not run or did not finish,
            as a code the customer's card translates (docs/1027 §6): backup_failed = the backup taken before every automatic
            repair failed, so nothing was changed; box_unreachable = the site's server could not be reached; repair_failed =
            the repair ran and did not work; files_unmovable = some files sit inside a theme or plugin and are never moved
            automatically; needs_person = what was found is left for a person to review. Empty when nothing was refused; a
            repair that works clears it.
        site_id (str | Unset): Staff only.
        org_id (str | Unset): Staff only.
        domain (str | Unset): Staff list only.
        actor (str | Unset): Staff only.
        deep_clean (None | SiteIntegrityFindingDeepCleanType0 | Unset): Staff only. The last deep clean of this finding
            (V1 clean2's file half): the backup it took first, what it changed, the home page status before and after,
            whether the box put the files back by itself, and staff's undo. Null when none ran.
        pre_repair_backup (None | SiteIntegrityFindingPreRepairBackupType0 | Unset): Staff only. The backup taken on the
            box BEFORE this finding's automatic repair (`core`: wp-admin, wp-includes and the root PHP files; `db`: the
            database), and staff's restore of it (`POST .../restore_backup`). Null when no repair took one.
    """

    id: UUID
    kind: SiteIntegrityFindingKind
    state: SiteIntegrityFindingState
    first_seen_at: datetime.datetime
    last_seen_at: datetime.datetime
    version: str | Unset = UNSET
    files: list[str] | Unset = UNSET
    count: int | Unset = UNSET
    home: str | Unset = UNSET
    siteurl: str | Unset = UNSET
    repaired_at: datetime.datetime | None | Unset = UNSET
    repair_note: str | Unset = UNSET
    repair_reason: SiteIntegrityFindingRepairReason | Unset = UNSET
    site_id: str | Unset = UNSET
    org_id: str | Unset = UNSET
    domain: str | Unset = UNSET
    actor: str | Unset = UNSET
    deep_clean: None | SiteIntegrityFindingDeepCleanType0 | Unset = UNSET
    pre_repair_backup: None | SiteIntegrityFindingPreRepairBackupType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.site_integrity_finding_deep_clean_type_0 import SiteIntegrityFindingDeepCleanType0  # noqa: PLC0415
        from ..models.site_integrity_finding_pre_repair_backup_type_0 import SiteIntegrityFindingPreRepairBackupType0  # noqa: PLC0415

        id = str(self.id)

        kind = self.kind.value

        state = self.state.value

        first_seen_at = self.first_seen_at.isoformat()

        last_seen_at = self.last_seen_at.isoformat()

        version = self.version

        files: list[str] | Unset = UNSET
        if not isinstance(self.files, Unset):
            files = self.files

        count = self.count

        home = self.home

        siteurl = self.siteurl

        repaired_at: None | str | Unset
        if isinstance(self.repaired_at, Unset):
            repaired_at = UNSET
        elif isinstance(self.repaired_at, datetime.datetime):
            repaired_at = self.repaired_at.isoformat()
        else:
            repaired_at = self.repaired_at

        repair_note = self.repair_note

        repair_reason: str | Unset = UNSET
        if not isinstance(self.repair_reason, Unset):
            repair_reason = self.repair_reason.value

        site_id = self.site_id

        org_id = self.org_id

        domain = self.domain

        actor = self.actor

        deep_clean: dict[str, Any] | None | Unset
        if isinstance(self.deep_clean, Unset):
            deep_clean = UNSET
        elif isinstance(self.deep_clean, SiteIntegrityFindingDeepCleanType0):
            deep_clean = self.deep_clean.to_dict()
        else:
            deep_clean = self.deep_clean

        pre_repair_backup: dict[str, Any] | None | Unset
        if isinstance(self.pre_repair_backup, Unset):
            pre_repair_backup = UNSET
        elif isinstance(self.pre_repair_backup, SiteIntegrityFindingPreRepairBackupType0):
            pre_repair_backup = self.pre_repair_backup.to_dict()
        else:
            pre_repair_backup = self.pre_repair_backup

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "state": state,
                "first_seen_at": first_seen_at,
                "last_seen_at": last_seen_at,
            }
        )
        if version is not UNSET:
            field_dict["version"] = version
        if files is not UNSET:
            field_dict["files"] = files
        if count is not UNSET:
            field_dict["count"] = count
        if home is not UNSET:
            field_dict["home"] = home
        if siteurl is not UNSET:
            field_dict["siteurl"] = siteurl
        if repaired_at is not UNSET:
            field_dict["repaired_at"] = repaired_at
        if repair_note is not UNSET:
            field_dict["repair_note"] = repair_note
        if repair_reason is not UNSET:
            field_dict["repair_reason"] = repair_reason
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if domain is not UNSET:
            field_dict["domain"] = domain
        if actor is not UNSET:
            field_dict["actor"] = actor
        if deep_clean is not UNSET:
            field_dict["deep_clean"] = deep_clean
        if pre_repair_backup is not UNSET:
            field_dict["pre_repair_backup"] = pre_repair_backup

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_integrity_finding_deep_clean_type_0 import SiteIntegrityFindingDeepCleanType0  # noqa: PLC0415
        from ..models.site_integrity_finding_pre_repair_backup_type_0 import SiteIntegrityFindingPreRepairBackupType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SiteIntegrityFindingKind(d.pop("kind"))

        state = SiteIntegrityFindingState(d.pop("state"))

        first_seen_at = datetime.datetime.fromisoformat(d.pop("first_seen_at"))

        last_seen_at = datetime.datetime.fromisoformat(d.pop("last_seen_at"))

        version = d.pop("version", UNSET)

        files = cast(list[str], d.pop("files", UNSET))

        count = d.pop("count", UNSET)

        home = d.pop("home", UNSET)

        siteurl = d.pop("siteurl", UNSET)

        def _parse_repaired_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                repaired_at_type_0 = datetime.datetime.fromisoformat(data)

                return repaired_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        repaired_at = _parse_repaired_at(d.pop("repaired_at", UNSET))

        repair_note = d.pop("repair_note", UNSET)

        _repair_reason = d.pop("repair_reason", UNSET)
        repair_reason: SiteIntegrityFindingRepairReason | Unset
        if isinstance(_repair_reason, Unset):
            repair_reason = UNSET
        else:
            repair_reason = SiteIntegrityFindingRepairReason(_repair_reason)

        site_id = d.pop("site_id", UNSET)

        org_id = d.pop("org_id", UNSET)

        domain = d.pop("domain", UNSET)

        actor = d.pop("actor", UNSET)

        def _parse_deep_clean(data: object) -> None | SiteIntegrityFindingDeepCleanType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                deep_clean_type_0 = SiteIntegrityFindingDeepCleanType0.from_dict(data)

                return deep_clean_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteIntegrityFindingDeepCleanType0 | Unset, data)

        deep_clean = _parse_deep_clean(d.pop("deep_clean", UNSET))

        def _parse_pre_repair_backup(data: object) -> None | SiteIntegrityFindingPreRepairBackupType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                pre_repair_backup_type_0 = SiteIntegrityFindingPreRepairBackupType0.from_dict(data)

                return pre_repair_backup_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SiteIntegrityFindingPreRepairBackupType0 | Unset, data)

        pre_repair_backup = _parse_pre_repair_backup(d.pop("pre_repair_backup", UNSET))

        site_integrity_finding = cls(
            id=id,
            kind=kind,
            state=state,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            version=version,
            files=files,
            count=count,
            home=home,
            siteurl=siteurl,
            repaired_at=repaired_at,
            repair_note=repair_note,
            repair_reason=repair_reason,
            site_id=site_id,
            org_id=org_id,
            domain=domain,
            actor=actor,
            deep_clean=deep_clean,
            pre_repair_backup=pre_repair_backup,
        )

        site_integrity_finding.additional_properties = d
        return site_integrity_finding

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
