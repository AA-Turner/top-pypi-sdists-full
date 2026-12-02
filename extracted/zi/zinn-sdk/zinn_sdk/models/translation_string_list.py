from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.translation_string import TranslationString


T = TypeVar("T", bound="TranslationStringList")


@_attrs_define
class TranslationStringList:
    """
    Attributes:
        object_ref (str):
        locale (str):
        items (list[TranslationString]):
    """

    object_ref: str
    locale: str
    items: list[TranslationString]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        object_ref = self.object_ref

        locale = self.locale

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "object_ref": object_ref,
                "locale": locale,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.translation_string import TranslationString  # noqa: PLC0415

        d = dict(src_dict)
        object_ref = d.pop("object_ref")

        locale = d.pop("locale")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = TranslationString.from_dict(items_item_data)

            items.append(items_item)

        translation_string_list = cls(
            object_ref=object_ref,
            locale=locale,
            items=items,
        )

        translation_string_list.additional_properties = d
        return translation_string_list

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
