from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_site_migration_owner import AdminSiteMigrationOwner
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_site_migration_failed_items_item import AdminSiteMigrationFailedItemsItem
    from ..models.admin_site_migration_progress import AdminSiteMigrationProgress


T = TypeVar("T", bound="AdminSiteMigration")


@_attrs_define
class AdminSiteMigration:
    """One customer's inbound site migration as support sees it (L37, s1014).

    Attributes:
        job_id (UUID):
        site_id (UUID):
        org_id (UUID):
        source (str):
        status (str):
        items_failed (int):
        failed_items (list[AdminSiteMigrationFailedItemsItem]):
        workflow (str): Temporal status of an active job's workflow, or `unknown`.
        credentials_held (bool):
        stalled (bool):
        resumable (bool):
        site_domain (str | Unset):
        source_host (str | Unset):
        status_reason (str | Unset):
        message (str | Unset):
        progress (AdminSiteMigrationProgress | Unset): [done, total] for files, databases and mailboxes.
        owner (AdminSiteMigrationOwner | Unset):
        remedy (str | Unset):
        created_at (datetime.datetime | None | Unset):
        updated_at (datetime.datetime | None | Unset):
        finished_at (datetime.datetime | None | Unset):
    """

    job_id: UUID
    site_id: UUID
    org_id: UUID
    source: str
    status: str
    items_failed: int
    failed_items: list[AdminSiteMigrationFailedItemsItem]
    workflow: str
    credentials_held: bool
    stalled: bool
    resumable: bool
    site_domain: str | Unset = UNSET
    source_host: str | Unset = UNSET
    status_reason: str | Unset = UNSET
    message: str | Unset = UNSET
    progress: AdminSiteMigrationProgress | Unset = UNSET
    owner: AdminSiteMigrationOwner | Unset = UNSET
    remedy: str | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    updated_at: datetime.datetime | None | Unset = UNSET
    finished_at: datetime.datetime | None | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        job_id = str(self.job_id)

        site_id = str(self.site_id)

        org_id = str(self.org_id)

        source = self.source

        status = self.status

        items_failed = self.items_failed

        failed_items = []
        for failed_items_item_data in self.failed_items:
            failed_items_item = failed_items_item_data.to_dict()
            failed_items.append(failed_items_item)

        workflow = self.workflow

        credentials_held = self.credentials_held

        stalled = self.stalled

        resumable = self.resumable

        site_domain = self.site_domain

        source_host = self.source_host

        status_reason = self.status_reason

        message = self.message

        progress: dict[str, Any] | Unset = UNSET
        if not isinstance(self.progress, Unset):
            progress = self.progress.to_dict()

        owner: str | Unset = UNSET
        if not isinstance(self.owner, Unset):
            owner = self.owner.value

        remedy = self.remedy

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        updated_at: None | str | Unset
        if isinstance(self.updated_at, Unset):
            updated_at = UNSET
        elif isinstance(self.updated_at, datetime.datetime):
            updated_at = self.updated_at.isoformat()
        else:
            updated_at = self.updated_at

        finished_at: None | str | Unset
        if isinstance(self.finished_at, Unset):
            finished_at = UNSET
        elif isinstance(self.finished_at, datetime.datetime):
            finished_at = self.finished_at.isoformat()
        else:
            finished_at = self.finished_at

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "job_id": job_id,
                "site_id": site_id,
                "org_id": org_id,
                "source": source,
                "status": status,
                "items_failed": items_failed,
                "failed_items": failed_items,
                "workflow": workflow,
                "credentials_held": credentials_held,
                "stalled": stalled,
                "resumable": resumable,
            }
        )
        if site_domain is not UNSET:
            field_dict["site_domain"] = site_domain
        if source_host is not UNSET:
            field_dict["source_host"] = source_host
        if status_reason is not UNSET:
            field_dict["status_reason"] = status_reason
        if message is not UNSET:
            field_dict["message"] = message
        if progress is not UNSET:
            field_dict["progress"] = progress
        if owner is not UNSET:
            field_dict["owner"] = owner
        if remedy is not UNSET:
            field_dict["remedy"] = remedy
        if created_at is not UNSET:
            field_dict["created_at"] = created_at
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if finished_at is not UNSET:
            field_dict["finished_at"] = finished_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_site_migration_failed_items_item import AdminSiteMigrationFailedItemsItem  # noqa: PLC0415
        from ..models.admin_site_migration_progress import AdminSiteMigrationProgress  # noqa: PLC0415

        d = dict(src_dict)
        job_id = UUID(d.pop("job_id"))

        site_id = UUID(d.pop("site_id"))

        org_id = UUID(d.pop("org_id"))

        source = d.pop("source")

        status = d.pop("status")

        items_failed = d.pop("items_failed")

        failed_items = []
        _failed_items = d.pop("failed_items")
        for failed_items_item_data in _failed_items:
            failed_items_item = AdminSiteMigrationFailedItemsItem.from_dict(failed_items_item_data)

            failed_items.append(failed_items_item)

        workflow = d.pop("workflow")

        credentials_held = d.pop("credentials_held")

        stalled = d.pop("stalled")

        resumable = d.pop("resumable")

        site_domain = d.pop("site_domain", UNSET)

        source_host = d.pop("source_host", UNSET)

        status_reason = d.pop("status_reason", UNSET)

        message = d.pop("message", UNSET)

        _progress = d.pop("progress", UNSET)
        progress: AdminSiteMigrationProgress | Unset
        if isinstance(_progress, Unset):
            progress = UNSET
        else:
            progress = AdminSiteMigrationProgress.from_dict(_progress)

        _owner = d.pop("owner", UNSET)
        owner: AdminSiteMigrationOwner | Unset
        if isinstance(_owner, Unset):
            owner = UNSET
        else:
            owner = AdminSiteMigrationOwner(_owner)

        remedy = d.pop("remedy", UNSET)

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        def _parse_updated_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                updated_at_type_0 = datetime.datetime.fromisoformat(data)

                return updated_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        updated_at = _parse_updated_at(d.pop("updated_at", UNSET))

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

        admin_site_migration = cls(
            job_id=job_id,
            site_id=site_id,
            org_id=org_id,
            source=source,
            status=status,
            items_failed=items_failed,
            failed_items=failed_items,
            workflow=workflow,
            credentials_held=credentials_held,
            stalled=stalled,
            resumable=resumable,
            site_domain=site_domain,
            source_host=source_host,
            status_reason=status_reason,
            message=message,
            progress=progress,
            owner=owner,
            remedy=remedy,
            created_at=created_at,
            updated_at=updated_at,
            finished_at=finished_at,
        )

        return admin_site_migration
