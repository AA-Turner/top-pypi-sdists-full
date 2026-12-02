from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.plugin_support_diagnostics_extra import PluginSupportDiagnosticsExtra
    from ..models.plugin_support_diagnostics_plugins_item import PluginSupportDiagnosticsPluginsItem


T = TypeVar("T", bound="PluginSupportDiagnostics")


@_attrs_define
class PluginSupportDiagnostics:
    """Site facts the plugin collected. Stored only when `consent_diagnostics` is true.

    Attributes:
        site_url (str | Unset):
        wp_version (str | Unset):
        php_version (str | Unset):
        theme (str | Unset):
        plugins (list[PluginSupportDiagnosticsPluginsItem] | Unset):
        plugin_version (str | Unset):
        multisite (bool | Unset):
        error_log_excerpt (str | Unset):
        extra (PluginSupportDiagnosticsExtra | Unset):
    """

    site_url: str | Unset = UNSET
    wp_version: str | Unset = UNSET
    php_version: str | Unset = UNSET
    theme: str | Unset = UNSET
    plugins: list[PluginSupportDiagnosticsPluginsItem] | Unset = UNSET
    plugin_version: str | Unset = UNSET
    multisite: bool | Unset = UNSET
    error_log_excerpt: str | Unset = UNSET
    extra: PluginSupportDiagnosticsExtra | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_url = self.site_url

        wp_version = self.wp_version

        php_version = self.php_version

        theme = self.theme

        plugins: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.plugins, Unset):
            plugins = []
            for plugins_item_data in self.plugins:
                plugins_item = plugins_item_data.to_dict()
                plugins.append(plugins_item)

        plugin_version = self.plugin_version

        multisite = self.multisite

        error_log_excerpt = self.error_log_excerpt

        extra: dict[str, Any] | Unset = UNSET
        if not isinstance(self.extra, Unset):
            extra = self.extra.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if site_url is not UNSET:
            field_dict["site_url"] = site_url
        if wp_version is not UNSET:
            field_dict["wp_version"] = wp_version
        if php_version is not UNSET:
            field_dict["php_version"] = php_version
        if theme is not UNSET:
            field_dict["theme"] = theme
        if plugins is not UNSET:
            field_dict["plugins"] = plugins
        if plugin_version is not UNSET:
            field_dict["plugin_version"] = plugin_version
        if multisite is not UNSET:
            field_dict["multisite"] = multisite
        if error_log_excerpt is not UNSET:
            field_dict["error_log_excerpt"] = error_log_excerpt
        if extra is not UNSET:
            field_dict["extra"] = extra

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_support_diagnostics_extra import PluginSupportDiagnosticsExtra  # noqa: PLC0415
        from ..models.plugin_support_diagnostics_plugins_item import PluginSupportDiagnosticsPluginsItem  # noqa: PLC0415

        d = dict(src_dict)
        site_url = d.pop("site_url", UNSET)

        wp_version = d.pop("wp_version", UNSET)

        php_version = d.pop("php_version", UNSET)

        theme = d.pop("theme", UNSET)

        _plugins = d.pop("plugins", UNSET)
        plugins: list[PluginSupportDiagnosticsPluginsItem] | Unset = UNSET
        if _plugins is not UNSET:
            plugins = []
            for plugins_item_data in _plugins:
                plugins_item = PluginSupportDiagnosticsPluginsItem.from_dict(plugins_item_data)

                plugins.append(plugins_item)

        plugin_version = d.pop("plugin_version", UNSET)

        multisite = d.pop("multisite", UNSET)

        error_log_excerpt = d.pop("error_log_excerpt", UNSET)

        _extra = d.pop("extra", UNSET)
        extra: PluginSupportDiagnosticsExtra | Unset
        if isinstance(_extra, Unset):
            extra = UNSET
        else:
            extra = PluginSupportDiagnosticsExtra.from_dict(_extra)

        plugin_support_diagnostics = cls(
            site_url=site_url,
            wp_version=wp_version,
            php_version=php_version,
            theme=theme,
            plugins=plugins,
            plugin_version=plugin_version,
            multisite=multisite,
            error_log_excerpt=error_log_excerpt,
            extra=extra,
        )

        plugin_support_diagnostics.additional_properties = d
        return plugin_support_diagnostics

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
