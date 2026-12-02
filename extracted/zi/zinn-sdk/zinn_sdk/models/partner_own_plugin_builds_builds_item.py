from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_own_plugin_builds_builds_item_source import PartnerOwnPluginBuildsBuildsItemSource

if TYPE_CHECKING:
    from ..models.partner_own_plugin_builds_builds_item_manifest import PartnerOwnPluginBuildsBuildsItemManifest


T = TypeVar("T", bound="PartnerOwnPluginBuildsBuildsItem")


@_attrs_define
class PartnerOwnPluginBuildsBuildsItem:
    """
    Attributes:
        dir_ (str): The folder the build installs under.
        version (str):
        source (PartnerOwnPluginBuildsBuildsItemSource):
        digest (str): `<digest_version>:<sha256>`
        manifest (PartnerOwnPluginBuildsBuildsItemManifest): Every file of the build: `f` path -> size, `h` path ->
            sha256, `d` the directories. The per-file rule exempts a file inside one of our plugin folders only when its
            path is a released file and its size is within min(2 KB, 10%) of the released size; the sha256 is the integrity
            check and the malware-scan allowlist (a file of ours is known by its hash, never by its path).
    """

    dir_: str
    version: str
    source: PartnerOwnPluginBuildsBuildsItemSource
    digest: str
    manifest: PartnerOwnPluginBuildsBuildsItemManifest
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        dir_ = self.dir_

        version = self.version

        source = self.source.value

        digest = self.digest

        manifest = self.manifest.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "dir": dir_,
                "version": version,
                "source": source,
                "digest": digest,
                "manifest": manifest,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_own_plugin_builds_builds_item_manifest import PartnerOwnPluginBuildsBuildsItemManifest  # noqa: PLC0415

        d = dict(src_dict)
        dir_ = d.pop("dir")

        version = d.pop("version")

        source = PartnerOwnPluginBuildsBuildsItemSource(d.pop("source"))

        digest = d.pop("digest")

        manifest = PartnerOwnPluginBuildsBuildsItemManifest.from_dict(d.pop("manifest"))

        partner_own_plugin_builds_builds_item = cls(
            dir_=dir_,
            version=version,
            source=source,
            digest=digest,
            manifest=manifest,
        )

        partner_own_plugin_builds_builds_item.additional_properties = d
        return partner_own_plugin_builds_builds_item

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
