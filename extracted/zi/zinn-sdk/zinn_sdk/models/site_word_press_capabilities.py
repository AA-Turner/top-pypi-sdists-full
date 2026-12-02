from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteWordPressCapabilities")


@_attrs_define
class SiteWordPressCapabilities:
    """Which of the eleven WordPress operations this package type permits, keyed by our **stable machine identifiers** —
    never a vendor string and never display text, so they are usable as i18n key suffixes (§2.7). One read gates eleven
    buttons, so a customer never learns their plan's shape by pressing one and reading a refusal. A map rather than
    eleven fields because a twelfth capability then costs a catalogue entry rather than a change to this shape, the SDK
    and every client that parses it.

        Example:
            {'wp_plugins': True, 'wp_themes': True, 'wp_users': True, 'wp_admin_users': True, 'wp_search_replace': True,
                'wp_site_settings': True, 'wp_staging': True, 'wp_updates': True, 'wp_checksum': True, 'wp_database': True,
                'platform_reinstall': False}

    """

    additional_properties: dict[str, bool] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        site_word_press_capabilities = cls()

        site_word_press_capabilities.additional_properties = d
        return site_word_press_capabilities

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> bool:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: bool) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
