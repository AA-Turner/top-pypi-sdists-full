from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DomainBulkActionRequestMailbox")


@_attrs_define
class DomainBulkActionRequestMailbox:
    """Required for `mail_mailbox_add`, the mailbox added on every selected domain: `local` plus optional `send` /
    `receive` as in `MailboxCreate`. A `password` is refused with a 422: each domain's mailbox gets its own made
    password, shown once in that domain's result row.

        Attributes:
            local (str): The part before the `@`.
            send (bool | Unset):  Default: True.
            receive (bool | Unset):  Default: True.
    """

    local: str
    send: bool | Unset = True
    receive: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        local = self.local

        send = self.send

        receive = self.receive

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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        local = d.pop("local")

        send = d.pop("send", UNSET)

        receive = d.pop("receive", UNSET)

        domain_bulk_action_request_mailbox = cls(
            local=local,
            send=send,
            receive=receive,
        )

        domain_bulk_action_request_mailbox.additional_properties = d
        return domain_bulk_action_request_mailbox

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
