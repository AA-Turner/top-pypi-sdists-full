from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SiteProviderOptionsWordpressInstall")


@_attrs_define
class SiteProviderOptionsWordpressInstall:
    """What the create wizard's "Advanced" install options may offer (P3-060), from the same rule `POST /v1/sites`
    validates `wp_locale` and `wp_version` against.

        Attributes:
            locales (list[str]): WordPress locales a site may be installed in. Example: ['de_DE', 'en_US', 'fr_FR'].
            versions (list[str]): WordPress releases a customer may pin, newest first: the newest release of each branch our
                plugins are tested on and pass, plus the current release. Empty means only the latest is offered (omit
                `wp_version`). Example: ['7.1.2', '6.9.4'].
    """

    locales: list[str]
    versions: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        locales = self.locales

        versions = self.versions

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "locales": locales,
                "versions": versions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        locales = cast(list[str], d.pop("locales"))

        versions = cast(list[str], d.pop("versions"))

        site_provider_options_wordpress_install = cls(
            locales=locales,
            versions=versions,
        )

        site_provider_options_wordpress_install.additional_properties = d
        return site_provider_options_wordpress_install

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
