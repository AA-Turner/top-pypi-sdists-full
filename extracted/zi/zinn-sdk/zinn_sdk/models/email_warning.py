from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.email_warning_code import EmailWarningCode

T = TypeVar("T", bound="EmailWarning")


@_attrs_define
class EmailWarning:
    """MAILQUOTA (owner ruling 2026-11-11): the address is a REAL mailbox that cannot take mail right now, so messages we
    send it may bounce. Never a refusal: the buyer is told and carries on or changes the address. `code` is
    `mailbox_full`; `provider` names the mailbox provider ("Gmail", "Outlook") or is empty when it is not one we
    recognise.

        Attributes:
            code (EmailWarningCode):
            provider (str):  Example: Gmail.
    """

    code: EmailWarningCode
    provider: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        provider = self.provider

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "provider": provider,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = EmailWarningCode(d.pop("code"))

        provider = d.pop("provider")

        email_warning = cls(
            code=code,
            provider=provider,
        )

        email_warning.additional_properties = d
        return email_warning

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
