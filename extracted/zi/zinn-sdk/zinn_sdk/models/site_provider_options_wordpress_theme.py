from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_provider_options_wordpress_theme_modes_item import SiteProviderOptionsWordpressThemeModesItem

T = TypeVar("T", bound="SiteProviderOptionsWordpressTheme")


@_attrs_define
class SiteProviderOptionsWordpressTheme:
    """The answers this product line accepts for a new WordPress site's theme. `default` installs nothing (WordPress's own
    default theme in the current release), `choose` is `theme` on `POST /v1/sites`, and `random` is `random_theme` —
    offered on Footprint-Free only. Served from the same rule the create enforces.

        Attributes:
            modes (list[SiteProviderOptionsWordpressThemeModesItem]):  Example: ['default', 'choose', 'random'].
    """

    modes: list[SiteProviderOptionsWordpressThemeModesItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        modes = []
        for modes_item_data in self.modes:
            modes_item = modes_item_data.value
            modes.append(modes_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "modes": modes,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        modes = []
        _modes = d.pop("modes")
        for modes_item_data in _modes:
            modes_item = SiteProviderOptionsWordpressThemeModesItem(modes_item_data)

            modes.append(modes_item)

        site_provider_options_wordpress_theme = cls(
            modes=modes,
        )

        site_provider_options_wordpress_theme.additional_properties = d
        return site_provider_options_wordpress_theme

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
