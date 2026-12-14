from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ConfirmMyEmailChangeBody")


@_attrs_define
class ConfirmMyEmailChangeBody:
    """
    Attributes:
        ticket (str):
        code (str): The code mailed to the NEW address.
        old_code (str | Unset): ANS-098. The code mailed to the CURRENT address; both are required, so a stolen session
            alone cannot move the account. Omitted only when the start returned old_code_required false (that address was
            never confirmed).
    """

    ticket: str
    code: str
    old_code: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ticket = self.ticket

        code = self.code

        old_code = self.old_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ticket": ticket,
                "code": code,
            }
        )
        if old_code is not UNSET:
            field_dict["old_code"] = old_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ticket = d.pop("ticket")

        code = d.pop("code")

        old_code = d.pop("old_code", UNSET)

        confirm_my_email_change_body = cls(
            ticket=ticket,
            code=code,
            old_code=old_code,
        )

        confirm_my_email_change_body.additional_properties = d
        return confirm_my_email_change_body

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
