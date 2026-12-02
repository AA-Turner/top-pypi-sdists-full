from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.admin_abuse_match_kinds_item import AdminAbuseMatchKindsItem
from ..models.admin_abuse_match_outcome import AdminAbuseMatchOutcome
from ..models.admin_abuse_match_path import AdminAbuseMatchPath
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0


T = TypeVar("T", bound="AdminAbuseMatch")


@_attrs_define
class AdminAbuseMatch:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (AdminAbuseMatchPath):
        outcome (AdminAbuseMatchOutcome):
        kinds (list[AdminAbuseMatchKindsItem]):
        repeats (int):
        created_at (datetime.datetime):
        ban_id (None | Unset | UUID):
        org_id (None | Unset | UUID):
        org (AdminAbuseBanOrgType0 | None | Unset):
        updated_at (datetime.datetime | Unset):
        reviewed_at (datetime.datetime | None | Unset):
        reviewed_by (str | Unset):
    """

    id: UUID
    path: AdminAbuseMatchPath
    outcome: AdminAbuseMatchOutcome
    kinds: list[AdminAbuseMatchKindsItem]
    repeats: int
    created_at: datetime.datetime
    ban_id: None | Unset | UUID = UNSET
    org_id: None | Unset | UUID = UNSET
    org: AdminAbuseBanOrgType0 | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    reviewed_at: datetime.datetime | None | Unset = UNSET
    reviewed_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0  # noqa: PLC0415

        id = str(self.id)

        path = self.path.value

        outcome = self.outcome.value

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        repeats = self.repeats

        created_at = self.created_at.isoformat()

        ban_id: None | str | Unset
        if isinstance(self.ban_id, Unset):
            ban_id = UNSET
        elif isinstance(self.ban_id, UUID):
            ban_id = str(self.ban_id)
        else:
            ban_id = self.ban_id

        org_id: None | str | Unset
        if isinstance(self.org_id, Unset):
            org_id = UNSET
        elif isinstance(self.org_id, UUID):
            org_id = str(self.org_id)
        else:
            org_id = self.org_id

        org: dict[str, Any] | None | Unset
        if isinstance(self.org, Unset):
            org = UNSET
        elif isinstance(self.org, AdminAbuseBanOrgType0):
            org = self.org.to_dict()
        else:
            org = self.org

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        reviewed_at: None | str | Unset
        if isinstance(self.reviewed_at, Unset):
            reviewed_at = UNSET
        elif isinstance(self.reviewed_at, datetime.datetime):
            reviewed_at = self.reviewed_at.isoformat()
        else:
            reviewed_at = self.reviewed_at

        reviewed_by = self.reviewed_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "path": path,
                "outcome": outcome,
                "kinds": kinds,
                "repeats": repeats,
                "created_at": created_at,
            }
        )
        if ban_id is not UNSET:
            field_dict["ban_id"] = ban_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if org is not UNSET:
            field_dict["org"] = org
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at
        if reviewed_at is not UNSET:
            field_dict["reviewed_at"] = reviewed_at
        if reviewed_by is not UNSET:
            field_dict["reviewed_by"] = reviewed_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        path = AdminAbuseMatchPath(d.pop("path"))

        outcome = AdminAbuseMatchOutcome(d.pop("outcome"))

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = AdminAbuseMatchKindsItem(kinds_item_data)

            kinds.append(kinds_item)

        repeats = d.pop("repeats")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_ban_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ban_id_type_0 = UUID(data)

                return ban_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        ban_id = _parse_ban_id(d.pop("ban_id", UNSET))

        def _parse_org_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                org_id_type_0 = UUID(data)

                return org_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        org_id = _parse_org_id(d.pop("org_id", UNSET))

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

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        def _parse_reviewed_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                reviewed_at_type_0 = datetime.datetime.fromisoformat(data)

                return reviewed_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        reviewed_at = _parse_reviewed_at(d.pop("reviewed_at", UNSET))

        reviewed_by = d.pop("reviewed_by", UNSET)

        admin_abuse_match = cls(
            id=id,
            path=path,
            outcome=outcome,
            kinds=kinds,
            repeats=repeats,
            created_at=created_at,
            ban_id=ban_id,
            org_id=org_id,
            org=org,
            updated_at=updated_at,
            reviewed_at=reviewed_at,
            reviewed_by=reviewed_by,
        )

        admin_abuse_match.additional_properties = d
        return admin_abuse_match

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
