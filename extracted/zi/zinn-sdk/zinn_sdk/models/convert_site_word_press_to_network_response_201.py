from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.convert_site_word_press_to_network_response_201_data_item import (
        ConvertSiteWordPressToNetworkResponse201DataItem,
    )
    from ..models.word_press_network_site_mapping import WordPressNetworkSiteMapping


T = TypeVar("T", bound="ConvertSiteWordPressToNetworkResponse201")


@_attrs_define
class ConvertSiteWordPressToNetworkResponse201:
    """
    Attributes:
        is_multisite (bool):
        mappings (list[WordPressNetworkSiteMapping]):
        data (list[ConvertSiteWordPressToNetworkResponse201DataItem]):
    """

    is_multisite: bool
    mappings: list[WordPressNetworkSiteMapping]
    data: list[ConvertSiteWordPressToNetworkResponse201DataItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        is_multisite = self.is_multisite

        mappings = []
        for mappings_item_data in self.mappings:
            mappings_item = mappings_item_data.to_dict()
            mappings.append(mappings_item)

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "is_multisite": is_multisite,
                "mappings": mappings,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.convert_site_word_press_to_network_response_201_data_item import (
            ConvertSiteWordPressToNetworkResponse201DataItem,  # noqa: PLC0415
        )
        from ..models.word_press_network_site_mapping import WordPressNetworkSiteMapping  # noqa: PLC0415

        d = dict(src_dict)
        is_multisite = d.pop("is_multisite")

        mappings = []
        _mappings = d.pop("mappings")
        for mappings_item_data in _mappings:
            mappings_item = WordPressNetworkSiteMapping.from_dict(mappings_item_data)

            mappings.append(mappings_item)

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ConvertSiteWordPressToNetworkResponse201DataItem.from_dict(data_item_data)

            data.append(data_item)

        convert_site_word_press_to_network_response_201 = cls(
            is_multisite=is_multisite,
            mappings=mappings,
            data=data,
        )

        convert_site_word_press_to_network_response_201.additional_properties = d
        return convert_site_word_press_to_network_response_201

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
