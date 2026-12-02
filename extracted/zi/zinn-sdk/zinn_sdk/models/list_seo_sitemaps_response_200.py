from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_sitemap_status import SeoSitemapStatus


T = TypeVar("T", bound="ListSeoSitemapsResponse200")


@_attrs_define
class ListSeoSitemapsResponse200:
    """
    Attributes:
        sitemaps (list[SeoSitemapStatus]):
    """

    sitemaps: list[SeoSitemapStatus]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sitemaps = []
        for sitemaps_item_data in self.sitemaps:
            sitemaps_item = sitemaps_item_data.to_dict()
            sitemaps.append(sitemaps_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sitemaps": sitemaps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_sitemap_status import SeoSitemapStatus  # noqa: PLC0415

        d = dict(src_dict)
        sitemaps = []
        _sitemaps = d.pop("sitemaps")
        for sitemaps_item_data in _sitemaps:
            sitemaps_item = SeoSitemapStatus.from_dict(sitemaps_item_data)

            sitemaps.append(sitemaps_item)

        list_seo_sitemaps_response_200 = cls(
            sitemaps=sitemaps,
        )

        list_seo_sitemaps_response_200.additional_properties = d
        return list_seo_sitemaps_response_200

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
