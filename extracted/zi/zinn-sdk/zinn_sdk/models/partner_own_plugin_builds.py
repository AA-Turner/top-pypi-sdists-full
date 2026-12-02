from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_own_plugin_builds_builds_item import PartnerOwnPluginBuildsBuildsItem


T = TypeVar("T", bound="PartnerOwnPluginBuilds")


@_attrs_define
class PartnerOwnPluginBuilds:
    """
    Attributes:
        digest_version (str):  Example: v1.
        queued (int): How many `want` pairs were newly queued for a lookup.
        builds (list[PartnerOwnPluginBuildsBuildsItem]):
    """

    digest_version: str
    queued: int
    builds: list[PartnerOwnPluginBuildsBuildsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        digest_version = self.digest_version

        queued = self.queued

        builds = []
        for builds_item_data in self.builds:
            builds_item = builds_item_data.to_dict()
            builds.append(builds_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "digest_version": digest_version,
                "queued": queued,
                "builds": builds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_own_plugin_builds_builds_item import PartnerOwnPluginBuildsBuildsItem  # noqa: PLC0415

        d = dict(src_dict)
        digest_version = d.pop("digest_version")

        queued = d.pop("queued")

        builds = []
        _builds = d.pop("builds")
        for builds_item_data in _builds:
            builds_item = PartnerOwnPluginBuildsBuildsItem.from_dict(builds_item_data)

            builds.append(builds_item)

        partner_own_plugin_builds = cls(
            digest_version=digest_version,
            queued=queued,
            builds=builds,
        )

        partner_own_plugin_builds.additional_properties = d
        return partner_own_plugin_builds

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
