from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define

T = TypeVar("T", bound="BulkInstalledPlugin")


@_attrs_define
class BulkInstalledPlugin:
    """One plugin, and how far it reaches across the sites that were read.

    Attributes:
        name (str): WordPress's own plugin name — the directory folder, which is what `plugin_activate` takes. Example:
            wordpress-seo.
        installed_on (int): How many of the read sites carry it at all.
        active_on (int): How many have it switched on. Carried separately rather than derived: *"active on 3 of the 9
            that have it"* is the sentence somebody about to press **Deactivate** needs, and it cannot be recovered from one
            number.
        updatable_on (int): How many have an update waiting.
        versions (list[str]): Distinct versions seen, sorted. More than one is worth showing — a bulk update across a
            mixed estate behaves differently per site.
    """

    name: str
    installed_on: int
    active_on: int
    updatable_on: int
    versions: list[str]

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        installed_on = self.installed_on

        active_on = self.active_on

        updatable_on = self.updatable_on

        versions = self.versions

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "name": name,
                "installed_on": installed_on,
                "active_on": active_on,
                "updatable_on": updatable_on,
                "versions": versions,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        installed_on = d.pop("installed_on")

        active_on = d.pop("active_on")

        updatable_on = d.pop("updatable_on")

        versions = cast(list[str], d.pop("versions"))

        bulk_installed_plugin = cls(
            name=name,
            installed_on=installed_on,
            active_on=active_on,
            updatable_on=updatable_on,
            versions=versions,
        )

        return bulk_installed_plugin
