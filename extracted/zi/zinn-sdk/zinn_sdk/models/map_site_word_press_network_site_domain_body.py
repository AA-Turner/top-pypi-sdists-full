from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="MapSiteWordPressNetworkSiteDomainBody")


@_attrs_define
class MapSiteWordPressNetworkSiteDomainBody:
    """
    Attributes:
        domain (str): The hostname the sub-site should answer on. Example: shop.example.com.
    """

    domain: str

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "domain": domain,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        map_site_word_press_network_site_domain_body = cls(
            domain=domain,
        )

        return map_site_word_press_network_site_domain_body
