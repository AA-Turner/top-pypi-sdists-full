from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_google_ads_finding_kind import AdminGoogleAdsFindingKind
from ..models.admin_google_ads_finding_role import AdminGoogleAdsFindingRole
from ..models.admin_google_ads_finding_status import AdminGoogleAdsFindingStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_google_ads_finding_detail import AdminGoogleAdsFindingDetail


T = TypeVar("T", bound="AdminGoogleAdsFinding")


@_attrs_define
class AdminGoogleAdsFinding:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (AdminGoogleAdsFindingKind):
        key (str):
        status (AdminGoogleAdsFindingStatus): `watching` — an idea the autopilot has not proven yet (re-checked every
            audit, never listed); `undone` — an automatic change the owner reverted (never re-applied).
        detail (AdminGoogleAdsFindingDetail): The facts behind the finding (campaign, term, cost, list …) — figures, not
            sentences. A conflicting negative keyword (za-182) is kind `pacing` with `why: negative_conflict`, `decision`
            (`pause_keywords` · `narrow_negative` · `remove_negative`, or for a new negative the pre-check refused
            `add_exact` / `refused`), `reasons`, `negative`, `blocked`, `blocked_count`; once applied, `undo_requests` (what
            `undo` sends).
        actionable (bool): True when `apply` can change the account for it.
        role (AdminGoogleAdsFindingRole | Unset): Where it belongs (owner ruling 2026-10-13,
            `engine.adsreport.autopilot.role`).
        undoable (bool | Unset): True when `undo` can revert this automatic change.
        first_seen_at (datetime.datetime | Unset):
        last_seen_at (datetime.datetime | Unset):
        closed_at (datetime.datetime | None | Unset):
        closed_by (str | Unset):
    """

    id: UUID
    kind: AdminGoogleAdsFindingKind
    key: str
    status: AdminGoogleAdsFindingStatus
    detail: AdminGoogleAdsFindingDetail
    actionable: bool
    role: AdminGoogleAdsFindingRole | Unset = UNSET
    undoable: bool | Unset = UNSET
    first_seen_at: datetime.datetime | Unset = UNSET
    last_seen_at: datetime.datetime | Unset = UNSET
    closed_at: datetime.datetime | None | Unset = UNSET
    closed_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        kind = self.kind.value

        key = self.key

        status = self.status.value

        detail = self.detail.to_dict()

        actionable = self.actionable

        role: str | Unset = UNSET
        if not isinstance(self.role, Unset):
            role = self.role.value

        undoable = self.undoable

        first_seen_at: str | Unset = UNSET
        if not isinstance(self.first_seen_at, Unset):
            first_seen_at = self.first_seen_at.isoformat()

        last_seen_at: str | Unset = UNSET
        if not isinstance(self.last_seen_at, Unset):
            last_seen_at = self.last_seen_at.isoformat()

        closed_at: None | str | Unset
        if isinstance(self.closed_at, Unset):
            closed_at = UNSET
        elif isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        closed_by = self.closed_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "key": key,
                "status": status,
                "detail": detail,
                "actionable": actionable,
            }
        )
        if role is not UNSET:
            field_dict["role"] = role
        if undoable is not UNSET:
            field_dict["undoable"] = undoable
        if first_seen_at is not UNSET:
            field_dict["first_seen_at"] = first_seen_at
        if last_seen_at is not UNSET:
            field_dict["last_seen_at"] = last_seen_at
        if closed_at is not UNSET:
            field_dict["closed_at"] = closed_at
        if closed_by is not UNSET:
            field_dict["closed_by"] = closed_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_google_ads_finding_detail import AdminGoogleAdsFindingDetail  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        kind = AdminGoogleAdsFindingKind(d.pop("kind"))

        key = d.pop("key")

        status = AdminGoogleAdsFindingStatus(d.pop("status"))

        detail = AdminGoogleAdsFindingDetail.from_dict(d.pop("detail"))

        actionable = d.pop("actionable")

        _role = d.pop("role", UNSET)
        role: AdminGoogleAdsFindingRole | Unset
        if isinstance(_role, Unset):
            role = UNSET
        else:
            role = AdminGoogleAdsFindingRole(_role)

        undoable = d.pop("undoable", UNSET)

        _first_seen_at = d.pop("first_seen_at", UNSET)
        first_seen_at: datetime.datetime | Unset
        if isinstance(_first_seen_at, Unset):
            first_seen_at = UNSET
        else:
            first_seen_at = datetime.datetime.fromisoformat(_first_seen_at)

        _last_seen_at = d.pop("last_seen_at", UNSET)
        last_seen_at: datetime.datetime | Unset
        if isinstance(_last_seen_at, Unset):
            last_seen_at = UNSET
        else:
            last_seen_at = datetime.datetime.fromisoformat(_last_seen_at)

        def _parse_closed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                closed_at_type_0 = datetime.datetime.fromisoformat(data)

                return closed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        closed_at = _parse_closed_at(d.pop("closed_at", UNSET))

        closed_by = d.pop("closed_by", UNSET)

        admin_google_ads_finding = cls(
            id=id,
            kind=kind,
            key=key,
            status=status,
            detail=detail,
            actionable=actionable,
            role=role,
            undoable=undoable,
            first_seen_at=first_seen_at,
            last_seen_at=last_seen_at,
            closed_at=closed_at,
            closed_by=closed_by,
        )

        admin_google_ads_finding.additional_properties = d
        return admin_google_ads_finding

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
