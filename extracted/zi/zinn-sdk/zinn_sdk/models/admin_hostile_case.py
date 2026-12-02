from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_hostile_case_status import AdminHostileCaseStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_hostile_signal import AdminHostileSignal


T = TypeVar("T", bound="AdminHostileCase")


@_attrs_define
class AdminHostileCase:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_name (str):
        owner_email (str): Masked.
        status (AdminHostileCaseStatus):
        score (int):
        protected_reason (str): Empty, or why the sweep may only flag this account (has_paid, paid_subscription,
            not_a_customer, org_not_found).
        signals (list[AdminHostileSignal]):
        created_at (datetime.datetime):
        updated_at (datetime.datetime):
        revoked_keys (int):
        suspended_sites (int):
        ip_blocks (int):
        contained_at (datetime.datetime | None | Unset):
        contained_by (str | Unset):
        closed_at (datetime.datetime | None | Unset):
        closed_by (str | Unset):
        close_note (str | Unset):
    """

    id: UUID
    org_id: UUID
    org_name: str
    owner_email: str
    status: AdminHostileCaseStatus
    score: int
    protected_reason: str
    signals: list[AdminHostileSignal]
    created_at: datetime.datetime
    updated_at: datetime.datetime
    revoked_keys: int
    suspended_sites: int
    ip_blocks: int
    contained_at: datetime.datetime | None | Unset = UNSET
    contained_by: str | Unset = UNSET
    closed_at: datetime.datetime | None | Unset = UNSET
    closed_by: str | Unset = UNSET
    close_note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        org_id = str(self.org_id)

        org_name = self.org_name

        owner_email = self.owner_email

        status = self.status.value

        score = self.score

        protected_reason = self.protected_reason

        signals = []
        for signals_item_data in self.signals:
            signals_item = signals_item_data.to_dict()
            signals.append(signals_item)

        created_at = self.created_at.isoformat()

        updated_at = self.updated_at.isoformat()

        revoked_keys = self.revoked_keys

        suspended_sites = self.suspended_sites

        ip_blocks = self.ip_blocks

        contained_at: None | str | Unset
        if isinstance(self.contained_at, Unset):
            contained_at = UNSET
        elif isinstance(self.contained_at, datetime.datetime):
            contained_at = self.contained_at.isoformat()
        else:
            contained_at = self.contained_at

        contained_by = self.contained_by

        closed_at: None | str | Unset
        if isinstance(self.closed_at, Unset):
            closed_at = UNSET
        elif isinstance(self.closed_at, datetime.datetime):
            closed_at = self.closed_at.isoformat()
        else:
            closed_at = self.closed_at

        closed_by = self.closed_by

        close_note = self.close_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "org_name": org_name,
                "owner_email": owner_email,
                "status": status,
                "score": score,
                "protected_reason": protected_reason,
                "signals": signals,
                "created_at": created_at,
                "updated_at": updated_at,
                "revoked_keys": revoked_keys,
                "suspended_sites": suspended_sites,
                "ip_blocks": ip_blocks,
            }
        )
        if contained_at is not UNSET:
            field_dict["contained_at"] = contained_at
        if contained_by is not UNSET:
            field_dict["contained_by"] = contained_by
        if closed_at is not UNSET:
            field_dict["closed_at"] = closed_at
        if closed_by is not UNSET:
            field_dict["closed_by"] = closed_by
        if close_note is not UNSET:
            field_dict["close_note"] = close_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_hostile_signal import AdminHostileSignal  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        org_name = d.pop("org_name")

        owner_email = d.pop("owner_email")

        status = AdminHostileCaseStatus(d.pop("status"))

        score = d.pop("score")

        protected_reason = d.pop("protected_reason")

        signals = []
        _signals = d.pop("signals")
        for signals_item_data in _signals:
            signals_item = AdminHostileSignal.from_dict(signals_item_data)

            signals.append(signals_item)

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        updated_at = datetime.datetime.fromisoformat(d.pop("updated_at"))

        revoked_keys = d.pop("revoked_keys")

        suspended_sites = d.pop("suspended_sites")

        ip_blocks = d.pop("ip_blocks")

        def _parse_contained_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                contained_at_type_0 = datetime.datetime.fromisoformat(data)

                return contained_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        contained_at = _parse_contained_at(d.pop("contained_at", UNSET))

        contained_by = d.pop("contained_by", UNSET)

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

        close_note = d.pop("close_note", UNSET)

        admin_hostile_case = cls(
            id=id,
            org_id=org_id,
            org_name=org_name,
            owner_email=owner_email,
            status=status,
            score=score,
            protected_reason=protected_reason,
            signals=signals,
            created_at=created_at,
            updated_at=updated_at,
            revoked_keys=revoked_keys,
            suspended_sites=suspended_sites,
            ip_blocks=ip_blocks,
            contained_at=contained_at,
            contained_by=contained_by,
            closed_at=closed_at,
            closed_by=closed_by,
            close_note=close_note,
        )

        admin_hostile_case.additional_properties = d
        return admin_hostile_case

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
