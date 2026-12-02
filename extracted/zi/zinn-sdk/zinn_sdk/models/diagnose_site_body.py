from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="DiagnoseSiteBody")


@_attrs_define
class DiagnoseSiteBody:
    """
    Attributes:
        apply_fixes (bool | Unset): Set `false` to diagnose without applying anything. The default applies the safe
            list, which is the platform's ruled behaviour. Default: True.
    """

    apply_fixes: bool | Unset = True
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        apply_fixes = self.apply_fixes

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if apply_fixes is not UNSET:
            field_dict["apply_fixes"] = apply_fixes

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        apply_fixes = d.pop("apply_fixes", UNSET)

        diagnose_site_body = cls(
            apply_fixes=apply_fixes,
        )

        diagnose_site_body.additional_properties = d
        return diagnose_site_body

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
