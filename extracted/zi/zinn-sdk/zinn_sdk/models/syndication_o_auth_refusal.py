from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.syndication_o_auth_refusal_code import SyndicationOAuthRefusalCode

T = TypeVar("T", bound="SyndicationOAuthRefusal")


@_attrs_define
class SyndicationOAuthRefusal:
    """
    Attributes:
        code (SyndicationOAuthRefusalCode):
    """

    code: SyndicationOAuthRefusalCode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = SyndicationOAuthRefusalCode(d.pop("code"))

        syndication_o_auth_refusal = cls(
            code=code,
        )

        syndication_o_auth_refusal.additional_properties = d
        return syndication_o_auth_refusal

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
