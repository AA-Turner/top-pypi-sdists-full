from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.kb_entry_map_list_data_item_locales_additional_property import (
        KbEntryMapListDataItemLocalesAdditionalProperty,
    )


T = TypeVar("T", bound="KbEntryMapListDataItemLocales")


@_attrs_define
class KbEntryMapListDataItemLocales:
    """`locale -> {title, summary}`. Every locale we serve is present, filled with the English where there is no up-to-date
    translation, so a caller never writes the fallback a second time. `body` is deliberately absent — see the endpoint
    description.

        Example:
            {'en': {'title': 'My site is slow', 'summary': 'What to check first.'}, 'de': {'title': 'Meine Website ist
                langsam', 'summary': 'Was zuerst zu prüfen ist.'}}

    """

    additional_properties: dict[str, KbEntryMapListDataItemLocalesAdditionalProperty] = _attrs_field(
        init=False, factory=dict
    )

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        for prop_name, prop in self.additional_properties.items():
            field_dict[prop_name] = prop.to_dict()

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.kb_entry_map_list_data_item_locales_additional_property import (
            KbEntryMapListDataItemLocalesAdditionalProperty,  # noqa: PLC0415
        )

        d = dict(src_dict)
        kb_entry_map_list_data_item_locales = cls()

        additional_properties = {}
        for prop_name, prop_dict in d.items():
            additional_property = KbEntryMapListDataItemLocalesAdditionalProperty.from_dict(prop_dict)

            additional_properties[prop_name] = additional_property

        kb_entry_map_list_data_item_locales.additional_properties = additional_properties
        return kb_entry_map_list_data_item_locales

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> KbEntryMapListDataItemLocalesAdditionalProperty:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: KbEntryMapListDataItemLocalesAdditionalProperty) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
