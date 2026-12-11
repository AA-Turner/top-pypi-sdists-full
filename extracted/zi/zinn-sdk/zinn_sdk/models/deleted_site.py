from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.deleted_site_reason import DeletedSiteReason
from ..models.deleted_site_reason_code import DeletedSiteReasonCode
from ..types import UNSET, Unset

T = TypeVar("T", bound="DeletedSite")


@_attrs_define
class DeletedSite:
    """A site that has been deleted, and everything needed to decide whether it can come back. The record **outlives the
    site**, so it is still readable after the data itself has been destroyed — which is what lets a customer see that a
    site existed and when it became unrecoverable.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            site_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            org_id (UUID): UUIDv7 identifier — sortable by creation time. Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
            primary_domain (str):
            reason (DeletedSiteReason): Why it was deleted. `abuse` is restorable by staff only — a one-click customer
                restore of a site removed for terms enforcement would undo the enforcement.
            deleted_at (datetime.datetime): Soft delete — removed from serving. The data is still here.
            restorable (bool): Whether a restore would succeed **right now**. Reflects a real check that the backup object
                exists in storage — not a status column.
            reason_code (DeletedSiteReasonCode): Empty when restorable. Otherwise one of `no_backup`, `purged`,
                `domain_in_use`, `already_restored`, `abuse_hold`, `org_closed` (the account is closed: it must be reopened
                before any of its sites can come back), `no_server` (the site's server was released by its teardown, so bringing
                it back is a rebuild, not a restore). ⛔ A **code**, rendered by the client through its own catalogue — never a
                sentence from the engine, which would be English for ever.
            deleted_by (str | Unset):
            purge_due_at (datetime.datetime | None | Unset): **When the backup is purged and the site becomes permanently
                unrecoverable.** ⛔ Computed by the engine from the live retention policy, by the same function the purge sweep
                selects on. Never recompute it client-side.
            keep_days (int | None | Unset): Whole days between deletion and `purge_due_at`: the keep window this site got.
                Derived by the engine from the same two dates, so the screen never states a second figure.
            purged_at (datetime.datetime | None | Unset): Hard delete. Non-null means the data is gone and no restore is
                possible.
            restored_at (datetime.datetime | None | Unset):
            restore_requested_at (datetime.datetime | None | Unset): Set when the customer asked for this site back while
                the account was unpaid or the site's own plan had ended (a `restoreDeletedSite` refused as
                `not_in_good_standing`). The request is kept: when the account is paid again, or has a live plan on the site's
                line with room, before `purge_due_at`, the site is restored automatically and the customer is told
                (`site.restored_automatically`). With several such plans it waits for the customer to choose one. Cleared by
                that restore, by the purge, by a pending privacy erasure, or by `cancelDeletedSiteRestoreRequest`.
    """

    id: UUID
    site_id: UUID
    org_id: UUID
    primary_domain: str
    reason: DeletedSiteReason
    deleted_at: datetime.datetime
    restorable: bool
    reason_code: DeletedSiteReasonCode
    deleted_by: str | Unset = UNSET
    purge_due_at: datetime.datetime | None | Unset = UNSET
    keep_days: int | None | Unset = UNSET
    purged_at: datetime.datetime | None | Unset = UNSET
    restored_at: datetime.datetime | None | Unset = UNSET
    restore_requested_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        org_id = str(self.org_id)

        primary_domain = self.primary_domain

        reason = self.reason.value

        deleted_at = self.deleted_at.isoformat()

        restorable = self.restorable

        reason_code = self.reason_code.value

        deleted_by = self.deleted_by

        purge_due_at: None | str | Unset
        if isinstance(self.purge_due_at, Unset):
            purge_due_at = UNSET
        elif isinstance(self.purge_due_at, datetime.datetime):
            purge_due_at = self.purge_due_at.isoformat()
        else:
            purge_due_at = self.purge_due_at

        keep_days: int | None | Unset
        if isinstance(self.keep_days, Unset):
            keep_days = UNSET
        else:
            keep_days = self.keep_days

        purged_at: None | str | Unset
        if isinstance(self.purged_at, Unset):
            purged_at = UNSET
        elif isinstance(self.purged_at, datetime.datetime):
            purged_at = self.purged_at.isoformat()
        else:
            purged_at = self.purged_at

        restored_at: None | str | Unset
        if isinstance(self.restored_at, Unset):
            restored_at = UNSET
        elif isinstance(self.restored_at, datetime.datetime):
            restored_at = self.restored_at.isoformat()
        else:
            restored_at = self.restored_at

        restore_requested_at: None | str | Unset
        if isinstance(self.restore_requested_at, Unset):
            restore_requested_at = UNSET
        elif isinstance(self.restore_requested_at, datetime.datetime):
            restore_requested_at = self.restore_requested_at.isoformat()
        else:
            restore_requested_at = self.restore_requested_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "org_id": org_id,
                "primary_domain": primary_domain,
                "reason": reason,
                "deleted_at": deleted_at,
                "restorable": restorable,
                "reason_code": reason_code,
            }
        )
        if deleted_by is not UNSET:
            field_dict["deleted_by"] = deleted_by
        if purge_due_at is not UNSET:
            field_dict["purge_due_at"] = purge_due_at
        if keep_days is not UNSET:
            field_dict["keep_days"] = keep_days
        if purged_at is not UNSET:
            field_dict["purged_at"] = purged_at
        if restored_at is not UNSET:
            field_dict["restored_at"] = restored_at
        if restore_requested_at is not UNSET:
            field_dict["restore_requested_at"] = restore_requested_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        org_id = UUID(d.pop("org_id"))

        primary_domain = d.pop("primary_domain")

        reason = DeletedSiteReason(d.pop("reason"))

        deleted_at = datetime.datetime.fromisoformat(d.pop("deleted_at"))

        restorable = d.pop("restorable")

        reason_code = DeletedSiteReasonCode(d.pop("reason_code"))

        deleted_by = d.pop("deleted_by", UNSET)

        def _parse_purge_due_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purge_due_at_type_0 = datetime.datetime.fromisoformat(data)

                return purge_due_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        purge_due_at = _parse_purge_due_at(d.pop("purge_due_at", UNSET))

        def _parse_keep_days(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        keep_days = _parse_keep_days(d.pop("keep_days", UNSET))

        def _parse_purged_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                purged_at_type_0 = datetime.datetime.fromisoformat(data)

                return purged_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        purged_at = _parse_purged_at(d.pop("purged_at", UNSET))

        def _parse_restored_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restored_at_type_0 = datetime.datetime.fromisoformat(data)

                return restored_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        restored_at = _parse_restored_at(d.pop("restored_at", UNSET))

        def _parse_restore_requested_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                restore_requested_at_type_0 = datetime.datetime.fromisoformat(data)

                return restore_requested_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        restore_requested_at = _parse_restore_requested_at(d.pop("restore_requested_at", UNSET))

        deleted_site = cls(
            id=id,
            site_id=site_id,
            org_id=org_id,
            primary_domain=primary_domain,
            reason=reason,
            deleted_at=deleted_at,
            restorable=restorable,
            reason_code=reason_code,
            deleted_by=deleted_by,
            purge_due_at=purge_due_at,
            keep_days=keep_days,
            purged_at=purged_at,
            restored_at=restored_at,
            restore_requested_at=restore_requested_at,
        )

        deleted_site.additional_properties = d
        return deleted_site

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
