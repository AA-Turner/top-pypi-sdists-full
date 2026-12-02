from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

from ..models.admin_site_transfer_status import AdminSiteTransferStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_site_transfer_blockers_item import AdminSiteTransferBlockersItem
    from ..models.admin_site_transfer_move_report import AdminSiteTransferMoveReport


T = TypeVar("T", bound="AdminSiteTransfer")


@_attrs_define
class AdminSiteTransfer:
    """One site ownership transfer as staff see it — **both** organizations named, plus who did what and what actually
    moved.

        Attributes:
            id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            from_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            to_org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            status (AdminSiteTransferStatus):
            include_domain (bool):
            expires_at (datetime.datetime):
            created_at (datetime.datetime):
            primary_domain (str | Unset):
            recipient_email (str | Unset):
            decided_at (datetime.datetime | None | Unset):
            created_by (str | Unset):
            decided_by (str | Unset):
            forced_reason (str | Unset): Why staff overrode a refusal. Empty on a transfer nobody forced.
            failure_reason (str | Unset):
            blockers (list[AdminSiteTransferBlockersItem] | Unset): What the guard said at the last decision — **codes and
                sides only, no amounts**. The transfer row is visible to both organizations under RLS, so it never holds either
                party's financial figures. Re-run the preview for the numbers.
            move_report (AdminSiteTransferMoveReport | Unset): Per-table row counts from the move — the evidence that what
                changed hands is what the transfer registry says should have.
            can_force (bool | Unset): Whether the force can act on this transfer, decided by the engine.

                ⛔ **Do not recompute this from `status`.** `status` is the *effective* status and reads `expired` for a pending
                offer past its fourteen-day deadline — which is exactly the offer staff are asked to rescue, because the sending
                company dissolved a month ago. A console gating its button on that string hides the control in precisely the
                case it was built for.
    """

    id: UUID
    site_id: UUID
    from_org_id: UUID
    to_org_id: UUID
    status: AdminSiteTransferStatus
    include_domain: bool
    expires_at: datetime.datetime
    created_at: datetime.datetime
    primary_domain: str | Unset = UNSET
    recipient_email: str | Unset = UNSET
    decided_at: datetime.datetime | None | Unset = UNSET
    created_by: str | Unset = UNSET
    decided_by: str | Unset = UNSET
    forced_reason: str | Unset = UNSET
    failure_reason: str | Unset = UNSET
    blockers: list[AdminSiteTransferBlockersItem] | Unset = UNSET
    move_report: AdminSiteTransferMoveReport | Unset = UNSET
    can_force: bool | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        site_id = str(self.site_id)

        from_org_id = str(self.from_org_id)

        to_org_id = str(self.to_org_id)

        status = self.status.value

        include_domain = self.include_domain

        expires_at = self.expires_at.isoformat()

        created_at = self.created_at.isoformat()

        primary_domain = self.primary_domain

        recipient_email = self.recipient_email

        decided_at: None | str | Unset
        if isinstance(self.decided_at, Unset):
            decided_at = UNSET
        elif isinstance(self.decided_at, datetime.datetime):
            decided_at = self.decided_at.isoformat()
        else:
            decided_at = self.decided_at

        created_by = self.created_by

        decided_by = self.decided_by

        forced_reason = self.forced_reason

        failure_reason = self.failure_reason

        blockers: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.blockers, Unset):
            blockers = []
            for blockers_item_data in self.blockers:
                blockers_item = blockers_item_data.to_dict()
                blockers.append(blockers_item)

        move_report: dict[str, Any] | Unset = UNSET
        if not isinstance(self.move_report, Unset):
            move_report = self.move_report.to_dict()

        can_force = self.can_force

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "id": id,
                "site_id": site_id,
                "from_org_id": from_org_id,
                "to_org_id": to_org_id,
                "status": status,
                "include_domain": include_domain,
                "expires_at": expires_at,
                "created_at": created_at,
            }
        )
        if primary_domain is not UNSET:
            field_dict["primary_domain"] = primary_domain
        if recipient_email is not UNSET:
            field_dict["recipient_email"] = recipient_email
        if decided_at is not UNSET:
            field_dict["decided_at"] = decided_at
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if decided_by is not UNSET:
            field_dict["decided_by"] = decided_by
        if forced_reason is not UNSET:
            field_dict["forced_reason"] = forced_reason
        if failure_reason is not UNSET:
            field_dict["failure_reason"] = failure_reason
        if blockers is not UNSET:
            field_dict["blockers"] = blockers
        if move_report is not UNSET:
            field_dict["move_report"] = move_report
        if can_force is not UNSET:
            field_dict["can_force"] = can_force

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_site_transfer_blockers_item import AdminSiteTransferBlockersItem  # noqa: PLC0415
        from ..models.admin_site_transfer_move_report import AdminSiteTransferMoveReport  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        site_id = UUID(d.pop("site_id"))

        from_org_id = UUID(d.pop("from_org_id"))

        to_org_id = UUID(d.pop("to_org_id"))

        status = AdminSiteTransferStatus(d.pop("status"))

        include_domain = d.pop("include_domain")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        primary_domain = d.pop("primary_domain", UNSET)

        recipient_email = d.pop("recipient_email", UNSET)

        def _parse_decided_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                decided_at_type_0 = datetime.datetime.fromisoformat(data)

                return decided_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        decided_at = _parse_decided_at(d.pop("decided_at", UNSET))

        created_by = d.pop("created_by", UNSET)

        decided_by = d.pop("decided_by", UNSET)

        forced_reason = d.pop("forced_reason", UNSET)

        failure_reason = d.pop("failure_reason", UNSET)

        _blockers = d.pop("blockers", UNSET)
        blockers: list[AdminSiteTransferBlockersItem] | Unset = UNSET
        if _blockers is not UNSET:
            blockers = []
            for blockers_item_data in _blockers:
                blockers_item = AdminSiteTransferBlockersItem.from_dict(blockers_item_data)

                blockers.append(blockers_item)

        _move_report = d.pop("move_report", UNSET)
        move_report: AdminSiteTransferMoveReport | Unset
        if isinstance(_move_report, Unset):
            move_report = UNSET
        else:
            move_report = AdminSiteTransferMoveReport.from_dict(_move_report)

        can_force = d.pop("can_force", UNSET)

        admin_site_transfer = cls(
            id=id,
            site_id=site_id,
            from_org_id=from_org_id,
            to_org_id=to_org_id,
            status=status,
            include_domain=include_domain,
            expires_at=expires_at,
            created_at=created_at,
            primary_domain=primary_domain,
            recipient_email=recipient_email,
            decided_at=decided_at,
            created_by=created_by,
            decided_by=decided_by,
            forced_reason=forced_reason,
            failure_reason=failure_reason,
            blockers=blockers,
            move_report=move_report,
            can_force=can_force,
        )

        return admin_site_transfer
