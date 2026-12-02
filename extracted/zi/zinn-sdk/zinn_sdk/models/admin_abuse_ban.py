from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_abuse_ban_reason_code import AdminAbuseBanReasonCode
from ..models.admin_abuse_ban_scope import AdminAbuseBanScope
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_abuse_ban_identifiers import AdminAbuseBanIdentifiers
    from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0


T = TypeVar("T", bound="AdminAbuseBan")


@_attrs_define
class AdminAbuseBan:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        reason_code (AdminAbuseBanReasonCode):
        reason (str): Staff-only. Never shown to the customer.
        created_at (datetime.datetime):
        active (bool):
        identifiers (AdminAbuseBanIdentifiers): How many identifiers of each kind the ban remembers (kinds only, never
            values).
        scope (AdminAbuseBanScope | Unset): `account` = a banned account (locked). `identity` = a person with no account
            here, blocked by identifiers only; `org_id` then names no organisation and `org` is null.
        org_name (str | Unset):
        org (AdminAbuseBanOrgType0 | None | Unset):
        created_by (str | Unset):
        sessions_revoked (int | Unset):
        sessions_failed (int | Unset):
        matches (int | Unset):
        lifted_at (datetime.datetime | None | Unset):
        lifted_by (str | Unset):
        lift_note (str | Unset):
    """

    id: UUID
    org_id: UUID
    reason_code: AdminAbuseBanReasonCode
    reason: str
    created_at: datetime.datetime
    active: bool
    identifiers: AdminAbuseBanIdentifiers
    scope: AdminAbuseBanScope | Unset = UNSET
    org_name: str | Unset = UNSET
    org: AdminAbuseBanOrgType0 | None | Unset = UNSET
    created_by: str | Unset = UNSET
    sessions_revoked: int | Unset = UNSET
    sessions_failed: int | Unset = UNSET
    matches: int | Unset = UNSET
    lifted_at: datetime.datetime | None | Unset = UNSET
    lifted_by: str | Unset = UNSET
    lift_note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        reason_code = self.reason_code.value

        reason = self.reason

        created_at = self.created_at.isoformat()

        active = self.active

        identifiers = self.identifiers.to_dict()

        scope: str | Unset = UNSET
        if not isinstance(self.scope, Unset):
            scope = self.scope.value

        org_name = self.org_name

        org: dict[str, Any] | None | Unset
        if isinstance(self.org, Unset):
            org = UNSET
        elif isinstance(self.org, AdminAbuseBanOrgType0):
            org = self.org.to_dict()
        else:
            org = self.org

        created_by = self.created_by

        sessions_revoked = self.sessions_revoked

        sessions_failed = self.sessions_failed

        matches = self.matches

        lifted_at: None | str | Unset
        if isinstance(self.lifted_at, Unset):
            lifted_at = UNSET
        elif isinstance(self.lifted_at, datetime.datetime):
            lifted_at = self.lifted_at.isoformat()
        else:
            lifted_at = self.lifted_at

        lifted_by = self.lifted_by

        lift_note = self.lift_note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "reason_code": reason_code,
                "reason": reason,
                "created_at": created_at,
                "active": active,
                "identifiers": identifiers,
            }
        )
        if scope is not UNSET:
            field_dict["scope"] = scope
        if org_name is not UNSET:
            field_dict["org_name"] = org_name
        if org is not UNSET:
            field_dict["org"] = org
        if created_by is not UNSET:
            field_dict["created_by"] = created_by
        if sessions_revoked is not UNSET:
            field_dict["sessions_revoked"] = sessions_revoked
        if sessions_failed is not UNSET:
            field_dict["sessions_failed"] = sessions_failed
        if matches is not UNSET:
            field_dict["matches"] = matches
        if lifted_at is not UNSET:
            field_dict["lifted_at"] = lifted_at
        if lifted_by is not UNSET:
            field_dict["lifted_by"] = lifted_by
        if lift_note is not UNSET:
            field_dict["lift_note"] = lift_note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_abuse_ban_identifiers import AdminAbuseBanIdentifiers  # noqa: PLC0415
        from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        reason_code = AdminAbuseBanReasonCode(d.pop("reason_code"))

        reason = d.pop("reason")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        active = d.pop("active")

        identifiers = AdminAbuseBanIdentifiers.from_dict(d.pop("identifiers"))

        _scope = d.pop("scope", UNSET)
        scope: AdminAbuseBanScope | Unset
        if isinstance(_scope, Unset):
            scope = UNSET
        else:
            scope = AdminAbuseBanScope(_scope)

        org_name = d.pop("org_name", UNSET)

        def _parse_org(data: object) -> AdminAbuseBanOrgType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_admin_abuse_ban_org_type_0 = AdminAbuseBanOrgType0.from_dict(data)

                return componentsschemas_admin_abuse_ban_org_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AdminAbuseBanOrgType0 | None | Unset, data)

        org = _parse_org(d.pop("org", UNSET))

        created_by = d.pop("created_by", UNSET)

        sessions_revoked = d.pop("sessions_revoked", UNSET)

        sessions_failed = d.pop("sessions_failed", UNSET)

        matches = d.pop("matches", UNSET)

        def _parse_lifted_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                lifted_at_type_0 = datetime.datetime.fromisoformat(data)

                return lifted_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        lifted_at = _parse_lifted_at(d.pop("lifted_at", UNSET))

        lifted_by = d.pop("lifted_by", UNSET)

        lift_note = d.pop("lift_note", UNSET)

        admin_abuse_ban = cls(
            id=id,
            org_id=org_id,
            reason_code=reason_code,
            reason=reason,
            created_at=created_at,
            active=active,
            identifiers=identifiers,
            scope=scope,
            org_name=org_name,
            org=org,
            created_by=created_by,
            sessions_revoked=sessions_revoked,
            sessions_failed=sessions_failed,
            matches=matches,
            lifted_at=lifted_at,
            lifted_by=lifted_by,
            lift_note=lift_note,
        )

        admin_abuse_ban.additional_properties = d
        return admin_abuse_ban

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
