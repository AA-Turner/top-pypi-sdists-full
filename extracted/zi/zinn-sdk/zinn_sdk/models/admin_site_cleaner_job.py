from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cleaner_job_kind import SiteCleanerJobKind
from ..models.site_cleaner_job_message_code_type_1 import SiteCleanerJobMessageCodeType1
from ..models.site_cleaner_job_message_code_type_2_type_1 import SiteCleanerJobMessageCodeType2Type1
from ..models.site_cleaner_job_message_code_type_3_type_1 import SiteCleanerJobMessageCodeType3Type1
from ..models.site_cleaner_job_state import SiteCleanerJobState
from ..models.site_cleaner_job_trigger import SiteCleanerJobTrigger
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_cleaner_item import SiteCleanerItem
    from ..models.site_cleaner_job_message_params import SiteCleanerJobMessageParams
    from ..models.site_cleaner_job_totals import SiteCleanerJobTotals


T = TypeVar("T", bound="AdminSiteCleanerJob")


@_attrs_define
class AdminSiteCleanerJob:
    """
    Attributes:
        id (UUID):
        kind (SiteCleanerJobKind):
        trigger (SiteCleanerJobTrigger):
        state (SiteCleanerJobState):
        message (str): The outcome sentence in English (staff read it). A customer surface words a failure from
            message_code instead.
        has_backup (bool): Whether a backup was taken before the clean.
        created_at (datetime.datetime | None):
        cms (str | Unset): The application detected: wordpress, joomla, drupal, prestashop, opencart, grav, mediawiki,
            laravel, phpbb, matomo, owncloud, nextcloud or other.
        message_code (None | SiteCleanerJobMessageCodeType1 | SiteCleanerJobMessageCodeType2Type1 |
            SiteCleanerJobMessageCodeType3Type1 | Unset): The class of a failed job's message, for wording it in the
            reader's language; null when the job did not fail or the sentence has no class.
        message_params (SiteCleanerJobMessageParams | Unset): Values the message_code sentence needs; cms_no_answer
            carries cms (the application's name, e.g. WordPress).
        totals (SiteCleanerJobTotals | Unset): count, mb, files, rows of the selected (clean) or default-ticked (scan)
            items.
        selected (list[str] | Unset):
        saved_mb (float | Unset):
        saved_files (int | Unset):
        saved_db_mb (float | Unset):
        removed_count (int | Unset):
        backup_expires_at (datetime.datetime | None | Unset):
        undo_of (None | Unset | UUID):
        started_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
        items (list[SiteCleanerItem] | Unset):
        site_id (UUID | Unset):
        site_domain (str | Unset):
        org_id (UUID | Unset):
        requested_by (str | Unset):
    """

    id: UUID
    kind: SiteCleanerJobKind
    trigger: SiteCleanerJobTrigger
    state: SiteCleanerJobState
    message: str
    has_backup: bool
    created_at: datetime.datetime | None
    cms: str | Unset = UNSET
    message_code: (
        None
        | SiteCleanerJobMessageCodeType1
        | SiteCleanerJobMessageCodeType2Type1
        | SiteCleanerJobMessageCodeType3Type1
        | Unset
    ) = UNSET
    message_params: SiteCleanerJobMessageParams | Unset = UNSET
    totals: SiteCleanerJobTotals | Unset = UNSET
    selected: list[str] | Unset = UNSET
    saved_mb: float | Unset = UNSET
    saved_files: int | Unset = UNSET
    saved_db_mb: float | Unset = UNSET
    removed_count: int | Unset = UNSET
    backup_expires_at: datetime.datetime | None | Unset = UNSET
    undo_of: None | Unset | UUID = UNSET
    started_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET
    items: list[SiteCleanerItem] | Unset = UNSET
    site_id: UUID | Unset = UNSET
    site_domain: str | Unset = UNSET
    org_id: UUID | Unset = UNSET
    requested_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        trigger = self.trigger.value

        state = self.state.value

        message = self.message

        has_backup = self.has_backup

        created_at: None | str
        if isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        cms = self.cms

        message_code: None | str | Unset
        if isinstance(self.message_code, Unset):
            message_code = UNSET
        elif isinstance(self.message_code, SiteCleanerJobMessageCodeType1):
            message_code = self.message_code.value
        elif isinstance(self.message_code, SiteCleanerJobMessageCodeType2Type1):
            message_code = self.message_code.value
        elif isinstance(self.message_code, SiteCleanerJobMessageCodeType3Type1):
            message_code = self.message_code.value
        else:
            message_code = self.message_code

        message_params: dict[str, Any] | Unset = UNSET
        if not isinstance(self.message_params, Unset):
            message_params = self.message_params.to_dict()

        totals: dict[str, Any] | Unset = UNSET
        if not isinstance(self.totals, Unset):
            totals = self.totals.to_dict()

        selected: list[str] | Unset = UNSET
        if not isinstance(self.selected, Unset):
            selected = self.selected

        saved_mb = self.saved_mb

        saved_files = self.saved_files

        saved_db_mb = self.saved_db_mb

        removed_count = self.removed_count

        backup_expires_at: None | str | Unset
        if isinstance(self.backup_expires_at, Unset):
            backup_expires_at = UNSET
        elif isinstance(self.backup_expires_at, datetime.datetime):
            backup_expires_at = self.backup_expires_at.isoformat()
        else:
            backup_expires_at = self.backup_expires_at

        undo_of: None | str | Unset
        if isinstance(self.undo_of, Unset):
            undo_of = UNSET
        elif isinstance(self.undo_of, UUID):
            undo_of = str(self.undo_of)
        else:
            undo_of = self.undo_of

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

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        site_id: str | Unset = UNSET
        if not isinstance(self.site_id, Unset):
            site_id = str(self.site_id)

        site_domain = self.site_domain

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        requested_by = self.requested_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "trigger": trigger,
                "state": state,
                "message": message,
                "has_backup": has_backup,
                "created_at": created_at,
            }
        )
        if cms is not UNSET:
            field_dict["cms"] = cms
        if message_code is not UNSET:
            field_dict["message_code"] = message_code
        if message_params is not UNSET:
            field_dict["message_params"] = message_params
        if totals is not UNSET:
            field_dict["totals"] = totals
        if selected is not UNSET:
            field_dict["selected"] = selected
        if saved_mb is not UNSET:
            field_dict["saved_mb"] = saved_mb
        if saved_files is not UNSET:
            field_dict["saved_files"] = saved_files
        if saved_db_mb is not UNSET:
            field_dict["saved_db_mb"] = saved_db_mb
        if removed_count is not UNSET:
            field_dict["removed_count"] = removed_count
        if backup_expires_at is not UNSET:
            field_dict["backup_expires_at"] = backup_expires_at
        if undo_of is not UNSET:
            field_dict["undo_of"] = undo_of
        if started_at is not UNSET:
            field_dict["started_at"] = started_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at
        if items is not UNSET:
            field_dict["items"] = items
        if site_id is not UNSET:
            field_dict["site_id"] = site_id
        if site_domain is not UNSET:
            field_dict["site_domain"] = site_domain
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if requested_by is not UNSET:
            field_dict["requested_by"] = requested_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_cleaner_item import SiteCleanerItem  # noqa: PLC0415
        from ..models.site_cleaner_job_message_params import SiteCleanerJobMessageParams  # noqa: PLC0415
        from ..models.site_cleaner_job_totals import SiteCleanerJobTotals  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = SiteCleanerJobKind(d.pop("kind"))

        trigger = SiteCleanerJobTrigger(d.pop("trigger"))

        state = SiteCleanerJobState(d.pop("state"))

        message = d.pop("message")

        has_backup = d.pop("has_backup")

        def _parse_created_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        created_at = _parse_created_at(d.pop("created_at"))

        cms = d.pop("cms", UNSET)

        def _parse_message_code(
            data: object,
        ) -> (
            None
            | SiteCleanerJobMessageCodeType1
            | SiteCleanerJobMessageCodeType2Type1
            | SiteCleanerJobMessageCodeType3Type1
            | Unset
        ):
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                message_code_type_1 = SiteCleanerJobMessageCodeType1(data)

                return message_code_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                message_code_type_2_type_1 = SiteCleanerJobMessageCodeType2Type1(data)

                return message_code_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                message_code_type_3_type_1 = SiteCleanerJobMessageCodeType3Type1(data)

                return message_code_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                None
                | SiteCleanerJobMessageCodeType1
                | SiteCleanerJobMessageCodeType2Type1
                | SiteCleanerJobMessageCodeType3Type1
                | Unset,
                data,
            )

        message_code = _parse_message_code(d.pop("message_code", UNSET))

        _message_params = d.pop("message_params", UNSET)
        message_params: SiteCleanerJobMessageParams | Unset
        if isinstance(_message_params, Unset):
            message_params = UNSET
        else:
            message_params = SiteCleanerJobMessageParams.from_dict(_message_params)

        _totals = d.pop("totals", UNSET)
        totals: SiteCleanerJobTotals | Unset
        if isinstance(_totals, Unset):
            totals = UNSET
        else:
            totals = SiteCleanerJobTotals.from_dict(_totals)

        selected = cast(list[str], d.pop("selected", UNSET))

        saved_mb = d.pop("saved_mb", UNSET)

        saved_files = d.pop("saved_files", UNSET)

        saved_db_mb = d.pop("saved_db_mb", UNSET)

        removed_count = d.pop("removed_count", UNSET)

        def _parse_backup_expires_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                backup_expires_at_type_0 = datetime.datetime.fromisoformat(data)

                return backup_expires_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        backup_expires_at = _parse_backup_expires_at(d.pop("backup_expires_at", UNSET))

        def _parse_undo_of(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                undo_of_type_0 = UUID(data)

                return undo_of_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        undo_of = _parse_undo_of(d.pop("undo_of", UNSET))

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

        _items = d.pop("items", UNSET)
        items: list[SiteCleanerItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = SiteCleanerItem.from_dict(items_item_data)

                items.append(items_item)

        _site_id = d.pop("site_id", UNSET)
        site_id: UUID | Unset
        if isinstance(_site_id, Unset):
            site_id = UNSET
        else:
            site_id = UUID(_site_id)

        site_domain = d.pop("site_domain", UNSET)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        requested_by = d.pop("requested_by", UNSET)

        admin_site_cleaner_job = cls(
            id=id,
            kind=kind,
            trigger=trigger,
            state=state,
            message=message,
            has_backup=has_backup,
            created_at=created_at,
            cms=cms,
            message_code=message_code,
            message_params=message_params,
            totals=totals,
            selected=selected,
            saved_mb=saved_mb,
            saved_files=saved_files,
            saved_db_mb=saved_db_mb,
            removed_count=removed_count,
            backup_expires_at=backup_expires_at,
            undo_of=undo_of,
            started_at=started_at,
            finished_at=finished_at,
            items=items,
            site_id=site_id,
            site_domain=site_domain,
            org_id=org_id,
            requested_by=requested_by,
        )

        admin_site_cleaner_job.additional_properties = d
        return admin_site_cleaner_job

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
