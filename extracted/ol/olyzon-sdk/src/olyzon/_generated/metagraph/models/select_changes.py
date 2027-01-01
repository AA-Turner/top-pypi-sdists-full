from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, BinaryIO, Generator, TextIO, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.property_option_change import PropertyOptionChange


T = TypeVar("T", bound="SelectChanges")


@_attrs_define
class SelectChanges:
    """A select's changes: `options` the whole new list, none left out. Its `multiple` never changes.

    Attributes:
        extensible (bool | Unset):
        options (list[PropertyOptionChange] | Unset):
    """

    extensible: bool | Unset = UNSET
    options: list[PropertyOptionChange] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.property_option_change import PropertyOptionChange  # noqa: PLC0415

        extensible = self.extensible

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
        if options is not UNSET:
            field_dict["options"] = options

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.property_option_change import PropertyOptionChange  # noqa: PLC0415

        d = dict(src_dict)
        extensible = d.pop("extensible", UNSET)

        _options = d.pop("options", UNSET)
        options: list[PropertyOptionChange] | Unset = UNSET
        if _options is not UNSET:
            options = []
            for options_item_data in _options:
                options_item = PropertyOptionChange.from_dict(options_item_data)

                options.append(options_item)

        select_changes = cls(
            extensible=extensible,
            options=options,
        )

        select_changes.additional_properties = d
        return select_changes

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
