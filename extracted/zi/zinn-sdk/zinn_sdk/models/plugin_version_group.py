from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_version_group_distribution import PluginVersionGroupDistribution
from ..models.plugin_version_group_kind import PluginVersionGroupKind

if TYPE_CHECKING:
    from ..models.plugin_version import PluginVersion


T = TypeVar("T", bound="PluginVersionGroup")


@_attrs_define
class PluginVersionGroup:
    """
    Attributes:
        slug (str):
        name (str):
        kind (PluginVersionGroupKind):
        distribution (PluginVersionGroupDistribution):
        releases (list[PluginVersion]): The current release first, then the older ones, newest first.
    """

    slug: str
    name: str
    kind: PluginVersionGroupKind
    distribution: PluginVersionGroupDistribution
    releases: list[PluginVersion]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        name = self.name

        kind = self.kind.value

        distribution = self.distribution.value

        releases = []
        for releases_item_data in self.releases:
            releases_item = releases_item_data.to_dict()
            releases.append(releases_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "kind": kind,
                "distribution": distribution,
                "releases": releases,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.plugin_version import PluginVersion  # noqa: PLC0415

        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        kind = PluginVersionGroupKind(d.pop("kind"))

        distribution = PluginVersionGroupDistribution(d.pop("distribution"))

        releases = []
        _releases = d.pop("releases")
        for releases_item_data in _releases:
            releases_item = PluginVersion.from_dict(releases_item_data)

            releases.append(releases_item)

        plugin_version_group = cls(
            slug=slug,
            name=name,
            kind=kind,
            distribution=distribution,
            releases=releases,
        )

        plugin_version_group.additional_properties = d
        return plugin_version_group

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
