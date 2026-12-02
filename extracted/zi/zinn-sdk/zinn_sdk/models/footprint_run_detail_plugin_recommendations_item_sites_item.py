from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define

T = TypeVar("T", bound="FootprintRunDetailPluginRecommendationsItemSitesItem")


@_attrs_define
class FootprintRunDetailPluginRecommendationsItemSitesItem:
    """
    Attributes:
        domain (str):
        site_id (None | UUID):
    """

    domain: str
    site_id: None | UUID

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        site_id: None | str
        if isinstance(self.site_id, UUID):
            site_id = str(self.site_id)
        else:
            site_id = self.site_id

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "domain": domain,
                "site_id": site_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        def _parse_site_id(data: object) -> None | UUID:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                site_id_type_0 = UUID(data)

                return site_id_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | UUID, data)

        site_id = _parse_site_id(d.pop("site_id"))

        footprint_run_detail_plugin_recommendations_item_sites_item = cls(
            domain=domain,
            site_id=site_id,
        )

        return footprint_run_detail_plugin_recommendations_item_sites_item
