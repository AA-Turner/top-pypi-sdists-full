from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.install_site_zinn_plugin_body_plugin import InstallSiteZinnPluginBodyPlugin

T = TypeVar("T", bound="InstallSiteZinnPluginBody")


@_attrs_define
class InstallSiteZinnPluginBody:
    """
    Attributes:
        plugin (InstallSiteZinnPluginBodyPlugin):
    """

    plugin: InstallSiteZinnPluginBodyPlugin

    def to_dict(self) -> dict[str, Any]:
        plugin = self.plugin.value

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plugin": plugin,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plugin = InstallSiteZinnPluginBodyPlugin(d.pop("plugin"))

        install_site_zinn_plugin_body = cls(
            plugin=plugin,
        )

        return install_site_zinn_plugin_body
