from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.map_site_word_press_network_site_domain_response_202_data_item import (
        MapSiteWordPressNetworkSiteDomainResponse202DataItem,
    )
    from ..models.map_site_word_press_network_site_domain_response_202_dns import (
        MapSiteWordPressNetworkSiteDomainResponse202Dns,
    )
    from ..models.word_press_network_site_mapping import WordPressNetworkSiteMapping


T = TypeVar("T", bound="MapSiteWordPressNetworkSiteDomainResponse202")


@_attrs_define
class MapSiteWordPressNetworkSiteDomainResponse202:
    """
    Attributes:
        is_multisite (bool):
        data (list[MapSiteWordPressNetworkSiteDomainResponse202DataItem]):
        dns (MapSiteWordPressNetworkSiteDomainResponse202Dns):
        mapping (WordPressNetworkSiteMapping): A request to serve a multisite sub-site on its own domain; the box steps
            run as a job.
    """

    is_multisite: bool
    data: list[MapSiteWordPressNetworkSiteDomainResponse202DataItem]
    dns: MapSiteWordPressNetworkSiteDomainResponse202Dns
    mapping: WordPressNetworkSiteMapping
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        is_multisite = self.is_multisite

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        dns = self.dns.to_dict()

        mapping = self.mapping.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "is_multisite": is_multisite,
                "data": data,
                "dns": dns,
                "mapping": mapping,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.map_site_word_press_network_site_domain_response_202_data_item import (
            MapSiteWordPressNetworkSiteDomainResponse202DataItem,  # noqa: PLC0415
        )
        from ..models.map_site_word_press_network_site_domain_response_202_dns import (
            MapSiteWordPressNetworkSiteDomainResponse202Dns,  # noqa: PLC0415
        )
        from ..models.word_press_network_site_mapping import WordPressNetworkSiteMapping  # noqa: PLC0415

        d = dict(src_dict)
        is_multisite = d.pop("is_multisite")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MapSiteWordPressNetworkSiteDomainResponse202DataItem.from_dict(data_item_data)

            data.append(data_item)

        dns = MapSiteWordPressNetworkSiteDomainResponse202Dns.from_dict(d.pop("dns"))

        mapping = WordPressNetworkSiteMapping.from_dict(d.pop("mapping"))

        map_site_word_press_network_site_domain_response_202 = cls(
            is_multisite=is_multisite,
            data=data,
            dns=dns,
            mapping=mapping,
        )

        map_site_word_press_network_site_domain_response_202.additional_properties = d
        return map_site_word_press_network_site_domain_response_202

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
