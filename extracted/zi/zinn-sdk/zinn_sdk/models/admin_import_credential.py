from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_import_credential_login import AdminImportCredentialLogin


T = TypeVar("T", bound="AdminImportCredential")


@_attrs_define
class AdminImportCredential:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        mailbox_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        address (str):
        move_ref (str):
        vault_path (str): Where the secret is kept (KV v2 `secret/orgs/<org>/mail-import/<move>/<mailbox>`).
        login (AdminImportCredentialLogin):
        expires_at (datetime.datetime):
        created_by (str):
        created_at (datetime.datetime):
        revoked_at (datetime.datetime | None | Unset):
        revoke_reason (str | Unset):
    """

    id: UUID
    mailbox_id: UUID
    address: str
    move_ref: str
    vault_path: str
    login: AdminImportCredentialLogin
    expires_at: datetime.datetime
    created_by: str
    created_at: datetime.datetime
    revoked_at: datetime.datetime | None | Unset = UNSET
    revoke_reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        mailbox_id = str(self.mailbox_id)

        address = self.address

        move_ref = self.move_ref

        vault_path = self.vault_path

        login = self.login.to_dict()

        expires_at = self.expires_at.isoformat()

        created_by = self.created_by

        created_at = self.created_at.isoformat()

        revoked_at: None | str | Unset
        if isinstance(self.revoked_at, Unset):
            revoked_at = UNSET
        elif isinstance(self.revoked_at, datetime.datetime):
            revoked_at = self.revoked_at.isoformat()
        else:
            revoked_at = self.revoked_at

        revoke_reason = self.revoke_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "mailbox_id": mailbox_id,
                "address": address,
                "move_ref": move_ref,
                "vault_path": vault_path,
                "login": login,
                "expires_at": expires_at,
                "created_by": created_by,
                "created_at": created_at,
            }
        )
        if revoked_at is not UNSET:
            field_dict["revoked_at"] = revoked_at
        if revoke_reason is not UNSET:
            field_dict["revoke_reason"] = revoke_reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_import_credential_login import AdminImportCredentialLogin  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        mailbox_id = UUID(d.pop("mailbox_id"))

        address = d.pop("address")

        move_ref = d.pop("move_ref")

        vault_path = d.pop("vault_path")

        login = AdminImportCredentialLogin.from_dict(d.pop("login"))

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        created_by = d.pop("created_by")

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_revoked_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                revoked_at_type_0 = datetime.datetime.fromisoformat(data)

                return revoked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at", UNSET))

        revoke_reason = d.pop("revoke_reason", UNSET)

        admin_import_credential = cls(
            id=id,
            mailbox_id=mailbox_id,
            address=address,
            move_ref=move_ref,
            vault_path=vault_path,
            login=login,
            expires_at=expires_at,
            created_by=created_by,
            created_at=created_at,
            revoked_at=revoked_at,
            revoke_reason=revoke_reason,
        )

        admin_import_credential.additional_properties = d
        return admin_import_credential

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
