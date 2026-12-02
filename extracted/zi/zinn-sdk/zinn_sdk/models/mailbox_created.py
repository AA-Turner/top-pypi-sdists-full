from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.mailbox import Mailbox


T = TypeVar("T", bound="MailboxCreated")


@_attrs_define
class MailboxCreated:
    """A just-created or just-reset mailbox **and its one-time password**. The only schema in this API that carries a
    mailbox password: it is never stored and cannot be read back, so this response is the single moment it exists
    outside the mail system.

        Attributes:
            mailbox (Mailbox): One mailbox. Never carries a password — see `MailboxCreated`.
            password (None | str): The password, shown once. `null` when the person chose it (`chosen: true` — a password
                somebody typed is never sent back), or when the backend reconciled to a mailbox that already existed and refused
                to rotate a live password.
            chosen (bool | Unset): `true` when the password set is the one sent in the request. Default: False.
    """

    mailbox: Mailbox
    password: None | str
    chosen: bool | Unset = False
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mailbox = self.mailbox.to_dict()

        password: None | str
        password = self.password

        chosen = self.chosen

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mailbox": mailbox,
                "password": password,
            }
        )
        if chosen is not UNSET:
            field_dict["chosen"] = chosen

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.mailbox import Mailbox  # noqa: PLC0415

        d = dict(src_dict)
        mailbox = Mailbox.from_dict(d.pop("mailbox"))

        def _parse_password(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        password = _parse_password(d.pop("password"))

        chosen = d.pop("chosen", UNSET)

        mailbox_created = cls(
            mailbox=mailbox,
            password=password,
            chosen=chosen,
        )

        mailbox_created.additional_properties = d
        return mailbox_created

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
