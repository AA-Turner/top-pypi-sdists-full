from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.site_login_check_update_places_item import SiteLoginCheckUpdatePlacesItem
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteLoginCheckUpdate")


@_attrs_define
class SiteLoginCheckUpdate:
    """
    Attributes:
        enabled (bool):
        places (list[SiteLoginCheckUpdatePlacesItem] | Unset): Which forms to protect (V1's `forms`). Omitted keeps the
            current choice.
    """

    enabled: bool
    places: list[SiteLoginCheckUpdatePlacesItem] | Unset = UNSET

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        places: list[str] | Unset = UNSET
        if not isinstance(self.places, Unset):
            places = []
            for places_item_data in self.places:
                places_item = places_item_data.value
                places.append(places_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "enabled": enabled,
            }
        )
        if places is not UNSET:
            field_dict["places"] = places

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        _places = d.pop("places", UNSET)
        places: list[SiteLoginCheckUpdatePlacesItem] | Unset = UNSET
        if _places is not UNSET:
            places = []
            for places_item_data in _places:
                places_item = SiteLoginCheckUpdatePlacesItem(places_item_data)

                places.append(places_item)

        site_login_check_update = cls(
            enabled=enabled,
            places=places,
        )

        return site_login_check_update
