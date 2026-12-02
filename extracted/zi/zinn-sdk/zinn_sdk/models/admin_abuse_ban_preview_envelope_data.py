from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0
    from ..models.admin_abuse_ban_preview_envelope_data_identifiers import AdminAbuseBanPreviewEnvelopeDataIdentifiers


T = TypeVar("T", bound="AdminAbuseBanPreviewEnvelopeData")


@_attrs_define
class AdminAbuseBanPreviewEnvelopeData:
    """
    Attributes:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org (AdminAbuseBanOrgType0 | None | Unset):
        banned (bool | Unset):
        identifiers (AdminAbuseBanPreviewEnvelopeDataIdentifiers | Unset):
        members (int | Unset):
        other_accounts (int | Unset):
    """

    org_id: UUID | Unset = UNSET
    org: AdminAbuseBanOrgType0 | None | Unset = UNSET
    banned: bool | Unset = UNSET
    identifiers: AdminAbuseBanPreviewEnvelopeDataIdentifiers | Unset = UNSET
    members: int | Unset = UNSET
    other_accounts: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0  # noqa: PLC0415

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        org: dict[str, Any] | None | Unset
        if isinstance(self.org, Unset):
            org = UNSET
        elif isinstance(self.org, AdminAbuseBanOrgType0):
            org = self.org.to_dict()
        else:
            org = self.org

        banned = self.banned

        identifiers: dict[str, Any] | Unset = UNSET
        if not isinstance(self.identifiers, Unset):
            identifiers = self.identifiers.to_dict()

        members = self.members

        other_accounts = self.other_accounts

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if org is not UNSET:
            field_dict["org"] = org
        if banned is not UNSET:
            field_dict["banned"] = banned
        if identifiers is not UNSET:
            field_dict["identifiers"] = identifiers
        if members is not UNSET:
            field_dict["members"] = members
        if other_accounts is not UNSET:
            field_dict["other_accounts"] = other_accounts

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_abuse_ban_org_type_0 import AdminAbuseBanOrgType0  # noqa: PLC0415
        from ..models.admin_abuse_ban_preview_envelope_data_identifiers import (
            AdminAbuseBanPreviewEnvelopeDataIdentifiers,  # noqa: PLC0415
        )

        d = dict(src_dict)
        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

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

        banned = d.pop("banned", UNSET)

        _identifiers = d.pop("identifiers", UNSET)
        identifiers: AdminAbuseBanPreviewEnvelopeDataIdentifiers | Unset
        if isinstance(_identifiers, Unset):
            identifiers = UNSET
        else:
            identifiers = AdminAbuseBanPreviewEnvelopeDataIdentifiers.from_dict(_identifiers)

        members = d.pop("members", UNSET)

        other_accounts = d.pop("other_accounts", UNSET)

        admin_abuse_ban_preview_envelope_data = cls(
            org_id=org_id,
            org=org,
            banned=banned,
            identifiers=identifiers,
            members=members,
            other_accounts=other_accounts,
        )

        admin_abuse_ban_preview_envelope_data.additional_properties = d
        return admin_abuse_ban_preview_envelope_data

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
