from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="AdminHaltOwnPluginVersionBody")


@_attrs_define
class AdminHaltOwnPluginVersionBody:
    """
    Attributes:
        plugin (str):  Example: tranzly.
        version (str):
        reason (str):
    """

    plugin: str
    version: str
    reason: str

    def to_dict(self) -> dict[str, Any]:
        plugin = self.plugin

        version = self.version

        reason = self.reason

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "plugin": plugin,
                "version": version,
                "reason": reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        plugin = d.pop("plugin")

        version = d.pop("version")

        reason = d.pop("reason")

        admin_halt_own_plugin_version_body = cls(
            plugin=plugin,
            version=version,
            reason=reason,
        )

        return admin_halt_own_plugin_version_body
