from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="VisibilitySpendWindowDays")


@_attrs_define
class VisibilitySpendWindowDays:
    """
    Attributes:
        recent (int | Unset):
        month (int | Unset):
    """

    recent: int | Unset = UNSET
    month: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recent = self.recent

        month = self.month

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if recent is not UNSET:
            field_dict["recent"] = recent
        if month is not UNSET:
            field_dict["month"] = month

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recent = d.pop("recent", UNSET)

        month = d.pop("month", UNSET)

        visibility_spend_window_days = cls(
            recent=recent,
            month=month,
        )

        visibility_spend_window_days.additional_properties = d
        return visibility_spend_window_days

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
