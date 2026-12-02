from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_data_overview_keys_item import SeoDataOverviewKeysItem
    from ..models.seo_data_overview_sites_item import SeoDataOverviewSitesItem


T = TypeVar("T", bound="SeoDataOverview")


@_attrs_define
class SeoDataOverview:
    """
    Attributes:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        sites (list[SeoDataOverviewSitesItem]):
        keys (list[SeoDataOverviewKeysItem]):
    """

    org_id: UUID
    sites: list[SeoDataOverviewSitesItem]
    keys: list[SeoDataOverviewKeysItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        org_id = str(self.org_id)

        sites = []
        for sites_item_data in self.sites:
            sites_item = sites_item_data.to_dict()
            sites.append(sites_item)

        keys = []
        for keys_item_data in self.keys:
            keys_item = keys_item_data.to_dict()
            keys.append(keys_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "org_id": org_id,
                "sites": sites,
                "keys": keys,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_data_overview_keys_item import SeoDataOverviewKeysItem  # noqa: PLC0415
        from ..models.seo_data_overview_sites_item import SeoDataOverviewSitesItem  # noqa: PLC0415

        d = dict(src_dict)
        org_id = UUID(d.pop("org_id"))

        sites = []
        _sites = d.pop("sites")
        for sites_item_data in _sites:
            sites_item = SeoDataOverviewSitesItem.from_dict(sites_item_data)

            sites.append(sites_item)

        keys = []
        _keys = d.pop("keys")
        for keys_item_data in _keys:
            keys_item = SeoDataOverviewKeysItem.from_dict(keys_item_data)

            keys.append(keys_item)

        seo_data_overview = cls(
            org_id=org_id,
            sites=sites,
            keys=keys,
        )

        seo_data_overview.additional_properties = d
        return seo_data_overview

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
