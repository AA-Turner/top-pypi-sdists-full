from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MailboxCreate")


@_attrs_define
class MailboxCreate:
    """
    Attributes:
        local (str): The part before the `@`.
        send (bool | Unset):  Default: True.
        receive (bool | Unset):  Default: True.
        password (str | Unset): Optional. The password the person chose. Checked before the mailbox is created (12–128
            characters, must not contain the address or domain name, must not appear in a known data breach); a refused one
            is a `422` and creates nothing. Never echoed back. Omitted → a strong password is generated and returned once.
    """

    local: str
    send: bool | Unset = True
    receive: bool | Unset = True
    password: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        local = self.local

        send = self.send

        receive = self.receive

        password = self.password

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "local": local,
            }
        )
        if send is not UNSET:
            field_dict["send"] = send
        if receive is not UNSET:
            field_dict["receive"] = receive
        if password is not UNSET:
            field_dict["password"] = password

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        local = d.pop("local")

        send = d.pop("send", UNSET)

        receive = d.pop("receive", UNSET)

        password = d.pop("password", UNSET)

        mailbox_create = cls(
            local=local,
            send=send,
            receive=receive,
            password=password,
        )

        mailbox_create.additional_properties = d
        return mailbox_create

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
