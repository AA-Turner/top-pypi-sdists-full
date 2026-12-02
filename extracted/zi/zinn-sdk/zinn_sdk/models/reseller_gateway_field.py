from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ResellerGatewayField")


@_attrs_define
class ResellerGatewayField:
    """One input on the connect form, served by the engine so adding a fourth gateway needs no frontend change.

    Attributes:
        key (str):
        title (str):
        purpose (str):
        where (str): The click path inside that provider's own dashboard.
        secret (bool): True ⇒ the value goes to Vault and is never returned.
        mandatory (bool):
        example (str | Unset): A shape hint for the placeholder, never a real value.
    """

    key: str
    title: str
    purpose: str
    where: str
    secret: bool
    mandatory: bool
    example: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        key = self.key

        title = self.title

        purpose = self.purpose

        where = self.where

        secret = self.secret

        mandatory = self.mandatory

        example = self.example

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "title": title,
                "purpose": purpose,
                "where": where,
                "secret": secret,
                "mandatory": mandatory,
            }
        )
        if example is not UNSET:
            field_dict["example"] = example

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        key = d.pop("key")

        title = d.pop("title")

        purpose = d.pop("purpose")

        where = d.pop("where")

        secret = d.pop("secret")

        mandatory = d.pop("mandatory")

        example = d.pop("example", UNSET)

        reseller_gateway_field = cls(
            key=key,
            title=title,
            purpose=purpose,
            where=where,
            secret=secret,
            mandatory=mandatory,
            example=example,
        )

        reseller_gateway_field.additional_properties = d
        return reseller_gateway_field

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
