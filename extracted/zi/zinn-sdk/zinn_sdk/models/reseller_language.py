from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ResellerLanguage")


@_attrs_define
class ResellerLanguage:
    """
    Attributes:
        code (str):
        name (str): The language's English name.
        native_name (str): The endonym, as its speakers write it.
        rtl (bool):
        offered (bool): Whether your clients may choose it. True for every language when you have made no choice.
    """

    code: str
    name: str
    native_name: str
    rtl: bool
    offered: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        name = self.name

        native_name = self.native_name

        rtl = self.rtl

        offered = self.offered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "name": name,
                "native_name": native_name,
                "rtl": rtl,
                "offered": offered,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        name = d.pop("name")

        native_name = d.pop("native_name")

        rtl = d.pop("rtl")

        offered = d.pop("offered")

        reseller_language = cls(
            code=code,
            name=name,
            native_name=native_name,
            rtl=rtl,
            offered=offered,
        )

        reseller_language.additional_properties = d
        return reseller_language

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
