from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteDiagnosisRefusedItem")


@_attrs_define
class SiteDiagnosisRefusedItem:
    """
    Attributes:
        remedy (str | Unset):
        code (str | Unset):
    """

    remedy: str | Unset = UNSET
    code: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        remedy = self.remedy

        code = self.code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if remedy is not UNSET:
            field_dict["remedy"] = remedy
        if code is not UNSET:
            field_dict["code"] = code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        remedy = d.pop("remedy", UNSET)

        code = d.pop("code", UNSET)

        site_diagnosis_refused_item = cls(
            remedy=remedy,
            code=code,
        )

        site_diagnosis_refused_item.additional_properties = d
        return site_diagnosis_refused_item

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
