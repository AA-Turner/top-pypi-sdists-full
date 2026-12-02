from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AccountImportPick")


@_attrs_define
class AccountImportPick:
    """
    Attributes:
        domain (str):
        stack_type (str | Unset): What the site runs; the new site is created with it. Default: 'wordpress'.
        include_mail (bool | Unset):  Default: True.
    """

    domain: str
    stack_type: str | Unset = "wordpress"
    include_mail: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        stack_type = self.stack_type

        include_mail = self.include_mail

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
            }
        )
        if stack_type is not UNSET:
            field_dict["stack_type"] = stack_type
        if include_mail is not UNSET:
            field_dict["include_mail"] = include_mail

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        stack_type = d.pop("stack_type", UNSET)

        include_mail = d.pop("include_mail", UNSET)

        account_import_pick = cls(
            domain=domain,
            stack_type=stack_type,
            include_mail=include_mail,
        )

        account_import_pick.additional_properties = d
        return account_import_pick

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
