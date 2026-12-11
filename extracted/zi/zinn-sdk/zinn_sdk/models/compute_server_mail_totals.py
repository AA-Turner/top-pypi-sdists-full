from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ComputeServerMailTotals")


@_attrs_define
class ComputeServerMailTotals:
    """
    Attributes:
        domains_with_mail (int):
        mailboxes (int):
        used_mb (int):
    """

    domains_with_mail: int
    mailboxes: int
    used_mb: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domains_with_mail = self.domains_with_mail

        mailboxes = self.mailboxes

        used_mb = self.used_mb

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domains_with_mail": domains_with_mail,
                "mailboxes": mailboxes,
                "used_mb": used_mb,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domains_with_mail = d.pop("domains_with_mail")

        mailboxes = d.pop("mailboxes")

        used_mb = d.pop("used_mb")

        compute_server_mail_totals = cls(
            domains_with_mail=domains_with_mail,
            mailboxes=mailboxes,
            used_mb=used_mb,
        )

        compute_server_mail_totals.additional_properties = d
        return compute_server_mail_totals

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
