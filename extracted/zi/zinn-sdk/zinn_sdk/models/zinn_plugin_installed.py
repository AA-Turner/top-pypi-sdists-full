from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.zinn_plugin_installed_source import ZinnPluginInstalledSource

T = TypeVar("T", bound="ZinnPluginInstalled")


@_attrs_define
class ZinnPluginInstalled:
    """Present only in the answer to `installSiteZinnPlugin`: what was installed and from where.

    Attributes:
        plugin (str):
        source (ZinnPluginInstalledSource): `zinn` = our own download server (the current release, SHA-256 verified);
            `wordpress_org` = the WordPress.org directory, used by itself once it lists the plugin.
        version (str): The release installed from our server; `""` for WordPress.org.
    """

    plugin: str
    source: ZinnPluginInstalledSource
    version: str

    def to_dict(self) -> dict[str, Any]:
        plugin = self.plugin

        source = self.source.value

        version = self.version

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plugin": plugin,
                "source": source,
                "version": version,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plugin = d.pop("plugin")

        source = ZinnPluginInstalledSource(d.pop("source"))

        version = d.pop("version")

        zinn_plugin_installed = cls(
            plugin=plugin,
            source=source,
            version=version,
        )

        return zinn_plugin_installed
