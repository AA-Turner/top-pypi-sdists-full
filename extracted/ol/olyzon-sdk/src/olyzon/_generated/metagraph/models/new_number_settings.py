from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NewNumberSettings")


@_attrs_define
class NewNumberSettings:
    """A number's settings, at a property's creation.

    Attributes:
        integer (bool | Unset):  Default: False.
        min_ (float | Unset):
        max_ (float | Unset):
    """

    integer: bool | Unset = False
    min_: float | Unset = UNSET
    max_: float | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        integer = self.integer

        min_ = self.min_

        max_ = self.max_

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if integer is not UNSET:
            field_dict["integer"] = integer
        if min_ is not UNSET:
            field_dict["min"] = min_
        if max_ is not UNSET:
            field_dict["max"] = max_

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        integer = d.pop("integer", UNSET)

        min_ = d.pop("min", UNSET)

        max_ = d.pop("max", UNSET)

        new_number_settings = cls(
            integer=integer,
            min_=min_,
            max_=max_,
        )

        new_number_settings.additional_properties = d
        return new_number_settings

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
