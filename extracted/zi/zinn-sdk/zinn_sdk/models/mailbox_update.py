from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MailboxUpdate")


@_attrs_define
class MailboxUpdate:
    """A partial change to a mailbox. At least one field must be present — an empty body is a 422 rather than a silent no-
    op, so a client bug is visible instead of looking like a successful save.

        Attributes:
            quota_mb (int | Unset): New mailbox size in MB. Capped by the plan allowance captured on the service, and above
                that by the backend package ceiling.
            send (bool | Unset): Whether the mailbox may send.
            receive (bool | Unset): Whether the mailbox may receive.
    """

    quota_mb: int | Unset = UNSET
    send: bool | Unset = UNSET
    receive: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        quota_mb = self.quota_mb

        send = self.send

        receive = self.receive

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if quota_mb is not UNSET:
            field_dict["quota_mb"] = quota_mb
        if send is not UNSET:
            field_dict["send"] = send
        if receive is not UNSET:
            field_dict["receive"] = receive

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        quota_mb = d.pop("quota_mb", UNSET)

        send = d.pop("send", UNSET)

        receive = d.pop("receive", UNSET)

        mailbox_update = cls(
            quota_mb=quota_mb,
            send=send,
            receive=receive,
        )

        mailbox_update.additional_properties = d
        return mailbox_update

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
