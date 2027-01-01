from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.new_property_option import NewPropertyOption


T = TypeVar("T", bound="NewSelectSettings")


@_attrs_define
class NewSelectSettings:
    """A select's settings, at a property's creation.

    Attributes:
        extensible (bool | Unset):  Default: False.
        multiple (bool | Unset):  Default: False.
        options (list[NewPropertyOption] | Unset): Its first options, by label: their keys are made from them.
    """

    extensible: bool | Unset = False
    multiple: bool | Unset = False
    options: list[NewPropertyOption] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.new_property_option import NewPropertyOption  # noqa: PLC0415

        extensible = self.extensible

        multiple = self.multiple

        options: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.options, Unset):
            options = []
            for options_item_data in self.options:
                options_item = options_item_data.to_dict()
                options.append(options_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if extensible is not UNSET:
            field_dict["extensible"] = extensible
        if multiple is not UNSET:
            field_dict["multiple"] = multiple
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.new_property_option import NewPropertyOption  # noqa: PLC0415

        d = dict(src_dict)
        extensible = d.pop("extensible", UNSET)

        multiple = d.pop("multiple", UNSET)

        _options = d.pop("options", UNSET)
        options: list[NewPropertyOption] | Unset = UNSET
        if _options is not UNSET:
            options = []
            for options_item_data in _options:
                options_item = NewPropertyOption.from_dict(options_item_data)

                options.append(options_item)

        new_select_settings = cls(
            extensible=extensible,
            multiple=multiple,
            options=options,
        )

        new_select_settings.additional_properties = d
        return new_select_settings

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
