from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.partner_proven_plugin_release import PartnerProvenPluginRelease


T = TypeVar("T", bound="PartnerProvenPluginReleases")


@_attrs_define
class PartnerProvenPluginReleases:
    """
    Attributes:
        releases (list[PartnerProvenPluginRelease]): At most one entry per plugin — its newest proven, unhalted version.
    """

    releases: list[PartnerProvenPluginRelease]

    def to_dict(self) -> dict[str, Any]:
        releases = []
        for releases_item_data in self.releases:
            releases_item = releases_item_data.to_dict()
            releases.append(releases_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "releases": releases,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_proven_plugin_release import PartnerProvenPluginRelease  # noqa: PLC0415

        d = dict(src_dict)
        releases = []
        _releases = d.pop("releases")
        for releases_item_data in _releases:
            releases_item = PartnerProvenPluginRelease.from_dict(releases_item_data)

            releases.append(releases_item)

        partner_proven_plugin_releases = cls(
            releases=releases,
        )

        return partner_proven_plugin_releases
