from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.list_site_word_press_network_sites_response_200_data_item import (
        ListSiteWordPressNetworkSitesResponse200DataItem,
    )
    from ..models.word_press_network_site_mapping import WordPressNetworkSiteMapping


T = TypeVar("T", bound="ListSiteWordPressNetworkSitesResponse200")


@_attrs_define
class ListSiteWordPressNetworkSitesResponse200:
    """
    Attributes:
        mappings (list[WordPressNetworkSiteMapping]): Each sub-site's newest domain mapping from the last day (empty on
            a single-site install).
        is_multisite (bool):
        data (list[ListSiteWordPressNetworkSitesResponse200DataItem]):
    """

    mappings: list[WordPressNetworkSiteMapping]
    is_multisite: bool
    data: list[ListSiteWordPressNetworkSitesResponse200DataItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        mappings = []
        for mappings_item_data in self.mappings:
            mappings_item = mappings_item_data.to_dict()
            mappings.append(mappings_item)

        is_multisite = self.is_multisite

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "mappings": mappings,
                "is_multisite": is_multisite,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_site_word_press_network_sites_response_200_data_item import (
            ListSiteWordPressNetworkSitesResponse200DataItem,  # noqa: PLC0415
        )
        from ..models.word_press_network_site_mapping import WordPressNetworkSiteMapping  # noqa: PLC0415

        d = dict(src_dict)
        mappings = []
        _mappings = d.pop("mappings")
        for mappings_item_data in _mappings:
            mappings_item = WordPressNetworkSiteMapping.from_dict(mappings_item_data)

            mappings.append(mappings_item)

        is_multisite = d.pop("is_multisite")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = ListSiteWordPressNetworkSitesResponse200DataItem.from_dict(data_item_data)

            data.append(data_item)

        list_site_word_press_network_sites_response_200 = cls(
            mappings=mappings,
            is_multisite=is_multisite,
            data=data,
        )

        list_site_word_press_network_sites_response_200.additional_properties = d
        return list_site_word_press_network_sites_response_200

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
