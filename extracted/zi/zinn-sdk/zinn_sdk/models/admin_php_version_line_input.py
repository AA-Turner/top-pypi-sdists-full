from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPhpVersionLineInput")


@_attrs_define
class AdminPhpVersionLineInput:
    """A per-line offering to set on add/update.

    Attributes:
        line (str): The product-line code. Example: mainstream.
        allowed (bool | Unset): Whether to offer the version to new sites on this line.
        is_default (bool | Unset): Whether to make it this line's default (forces `allowed`, demotes the prior default).
    """

    line: str
    allowed: bool | Unset = UNSET
    is_default: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        line = self.line

        allowed = self.allowed

        is_default = self.is_default

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "line": line,
            }
        )
        if allowed is not UNSET:
            field_dict["allowed"] = allowed
        if is_default is not UNSET:
            field_dict["is_default"] = is_default

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        line = d.pop("line")

        allowed = d.pop("allowed", UNSET)

        is_default = d.pop("is_default", UNSET)

        admin_php_version_line_input = cls(
            line=line,
            allowed=allowed,
            is_default=is_default,
        )

        admin_php_version_line_input.additional_properties = d
        return admin_php_version_line_input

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
