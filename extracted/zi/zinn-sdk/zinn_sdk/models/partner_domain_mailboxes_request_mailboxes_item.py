from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PartnerDomainMailboxesRequestMailboxesItem")


@_attrs_define
class PartnerDomainMailboxesRequestMailboxesItem:
    """
    Attributes:
        local (str): The part before the `@`, e.g. `info`.
        set_password_email (str): The customer's OWN existing address (not on this domain); the set-password link goes
            there.
    """

    local: str
    set_password_email: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        local = self.local

        set_password_email = self.set_password_email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "local": local,
                "set_password_email": set_password_email,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        local = d.pop("local")

        set_password_email = d.pop("set_password_email")

        partner_domain_mailboxes_request_mailboxes_item = cls(
            local=local,
            set_password_email=set_password_email,
        )

        partner_domain_mailboxes_request_mailboxes_item.additional_properties = d
        return partner_domain_mailboxes_request_mailboxes_item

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
