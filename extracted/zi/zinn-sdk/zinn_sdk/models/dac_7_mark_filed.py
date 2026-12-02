from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Dac7MarkFiled")


@_attrs_define
class Dac7MarkFiled:
    """
    Attributes:
        hmrc_reference (str | Unset): HMRC's submission reference, if you have it to hand.
        note (str | Unset):
    """

    hmrc_reference: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        hmrc_reference = self.hmrc_reference

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if hmrc_reference is not UNSET:
            field_dict["hmrc_reference"] = hmrc_reference
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        hmrc_reference = d.pop("hmrc_reference", UNSET)

        note = d.pop("note", UNSET)

        dac_7_mark_filed = cls(
            hmrc_reference=hmrc_reference,
            note=note,
        )

        dac_7_mark_filed.additional_properties = d
        return dac_7_mark_filed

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
