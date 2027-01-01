from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.property_option import PropertyOption


T = TypeVar("T", bound="SelectSettings")


@_attrs_define
class SelectSettings:
    """A select's settings.

    Attributes:
        extensible (bool): Whether a value may be a new label, which becomes an option (one with
            the same label, ignoring case, accents and spaces, is taken instead).
        multiple (bool): Whether a value is a list of options.
        options (list[PropertyOption]):
    """

    extensible: bool
    multiple: bool
    options: list[PropertyOption]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.property_option import PropertyOption  # noqa: PLC0415

        extensible = self.extensible

        multiple = self.multiple

        options = []
        for options_item_data in self.options:
            options_item = options_item_data.to_dict()
            options.append(options_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "extensible": extensible,
                "multiple": multiple,
                "options": options,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.property_option import PropertyOption  # noqa: PLC0415

        d = dict(src_dict)
        extensible = d.pop("extensible")

        multiple = d.pop("multiple")

        options = []
        _options = d.pop("options")
        for options_item_data in _options:
            options_item = PropertyOption.from_dict(options_item_data)

            options.append(options_item)

        select_settings = cls(
            extensible=extensible,
            multiple=multiple,
            options=options,
        )

        select_settings.additional_properties = d
        return select_settings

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
