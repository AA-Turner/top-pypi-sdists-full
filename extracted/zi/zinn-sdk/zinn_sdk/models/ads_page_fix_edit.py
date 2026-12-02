from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.ads_page_fix_edit_field import AdsPageFixEditField

T = TypeVar("T", bound="AdsPageFixEdit")


@_attrs_define
class AdsPageFixEdit:
    """
    Attributes:
        field (AdsPageFixEditField):
        before (str):
        after (str):
    """

    field: AdsPageFixEditField
    before: str
    after: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field = self.field.value

        before = self.before

        after = self.after

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "field": field,
                "before": before,
                "after": after,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        field = AdsPageFixEditField(d.pop("field"))

        before = d.pop("before")

        after = d.pop("after")

        ads_page_fix_edit = cls(
            field=field,
            before=before,
            after=after,
        )

        ads_page_fix_edit.additional_properties = d
        return ads_page_fix_edit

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
