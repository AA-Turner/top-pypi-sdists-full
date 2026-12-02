from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.ai_move_access import AiMoveAccess
    from ..models.update_ai_move_access_body_mailbox_passwords import UpdateAiMoveAccessBodyMailboxPasswords


T = TypeVar("T", bound="UpdateAiMoveAccessBody")


@_attrs_define
class UpdateAiMoveAccessBody:
    """
    Attributes:
        access (AiMoveAccess | Unset): At least one of `ssh`, `panel`, `ftp`; `database` and `wp_admin` help the checks.
        mailbox_passwords (UpdateAiMoveAccessBodyMailboxPasswords | Unset): Mailbox address -> password. Straight to
            Vault; never stored or returned.
        replace_confirmation (str | Unset): The site's domain typed back, to confirm replacing a site that has content.
        replace_site_id (None | Unset | UUID): When `needs` is `replace_existing`: the `existing_site.id` the move named
            — the site in the SAME organisation that already holds the domain — whose content the customer chooses to
            replace with the move. Sent with `replace_confirmation` (the domain, typed). A backup of that site is taken
            before anything is replaced and the switch-over can be rolled back for 30 days. The consent is audited
            (`site.migration.ai_move_replace_existing_consented`). A site that is not the one named, or a domain that does
            not match, is refused with 422 `replace_not_confirmed`. A site in another organisation is never offered.
    """

    access: AiMoveAccess | Unset = UNSET
    mailbox_passwords: UpdateAiMoveAccessBodyMailboxPasswords | Unset = UNSET
    replace_confirmation: str | Unset = UNSET
    replace_site_id: None | Unset | UUID = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        access: dict[str, Any] | Unset = UNSET
        if not isinstance(self.access, Unset):
            access = self.access.to_dict()

        mailbox_passwords: dict[str, Any] | Unset = UNSET
        if not isinstance(self.mailbox_passwords, Unset):
            mailbox_passwords = self.mailbox_passwords.to_dict()

        replace_confirmation = self.replace_confirmation

        replace_site_id: None | str | Unset
        if isinstance(self.replace_site_id, Unset):
            replace_site_id = UNSET
        elif isinstance(self.replace_site_id, UUID):
            replace_site_id = str(self.replace_site_id)
        else:
            replace_site_id = self.replace_site_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if access is not UNSET:
            field_dict["access"] = access
        if mailbox_passwords is not UNSET:
            field_dict["mailbox_passwords"] = mailbox_passwords
        if replace_confirmation is not UNSET:
            field_dict["replace_confirmation"] = replace_confirmation
        if replace_site_id is not UNSET:
            field_dict["replace_site_id"] = replace_site_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ai_move_access import AiMoveAccess  # noqa: PLC0415
        from ..models.update_ai_move_access_body_mailbox_passwords import UpdateAiMoveAccessBodyMailboxPasswords  # noqa: PLC0415

        d = dict(src_dict)
        _access = d.pop("access", UNSET)
        access: AiMoveAccess | Unset
        if isinstance(_access, Unset):
            access = UNSET
        else:
            access = AiMoveAccess.from_dict(_access)

        _mailbox_passwords = d.pop("mailbox_passwords", UNSET)
        mailbox_passwords: UpdateAiMoveAccessBodyMailboxPasswords | Unset
        if isinstance(_mailbox_passwords, Unset):
            mailbox_passwords = UNSET
        else:
            mailbox_passwords = UpdateAiMoveAccessBodyMailboxPasswords.from_dict(_mailbox_passwords)

        replace_confirmation = d.pop("replace_confirmation", UNSET)

        def _parse_replace_site_id(data: object) -> None | Unset | UUID:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                replace_site_id_type_0 = UUID(data)

                return replace_site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UUID, data)

        replace_site_id = _parse_replace_site_id(d.pop("replace_site_id", UNSET))

        update_ai_move_access_body = cls(
            access=access,
            mailbox_passwords=mailbox_passwords,
            replace_confirmation=replace_confirmation,
            replace_site_id=replace_site_id,
        )

        update_ai_move_access_body.additional_properties = d
        return update_ai_move_access_body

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
