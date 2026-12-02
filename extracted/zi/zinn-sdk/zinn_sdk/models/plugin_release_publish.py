from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.plugin_release_publish_distribution import PluginReleasePublishDistribution
from ..models.plugin_release_publish_kind import PluginReleasePublishKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="PluginReleasePublish")


@_attrs_define
class PluginReleasePublish:
    """
    Attributes:
        slug (str):
        name (str):
        version (str):
        package_sha256 (str): The digest you assert the archive has. The upload is refused unless the bytes match — it
            is your statement of what you meant to send, not a value we compute.
        package_base64 (str): The plugin zip, base64-encoded. Bounded by the 32 MB JSON body cap (about 24 MB of zip);
            send anything larger as the `package` part of a `multipart/form-data` request instead.
        kind (PluginReleasePublishKind | Unset): What is being published. Decides the structural checks the archive is
            held to — a WHMCS module has no `readme.txt` and its client lives in `lib/`, so holding it to WordPress's layout
            would refuse a correct artefact. ⛔ A kind we do not know how to validate is refused rather than published
            unchecked. Default: PluginReleasePublishKind.WORDPRESS_PLUGIN.
        distribution (PluginReleasePublishDistribution | Unset): Who may download it once published. Defaults to the
            CAUTIOUS value: a publisher who omits it gets a plugin signed-in customers can have and strangers cannot. The
            other default would silently make a private plugin world-readable, and that is a disclosure you cannot take back
            once a cache has it. Default: PluginReleasePublishDistribution.APP_ONLY.
        requires_wp (str | Unset):
        requires_php (str | Unset):
        tested_wp (str | Unset):
        changelog (str | Unset):
        homepage (str | Unset):
        make_current (bool | Unset): Whether this release becomes the one every installed site is offered. Defaults to
            false: publishing an artefact and starting a rollout are two decisions. Default: False.
    """

    slug: str
    name: str
    version: str
    package_sha256: str
    package_base64: str
    kind: PluginReleasePublishKind | Unset = PluginReleasePublishKind.WORDPRESS_PLUGIN
    distribution: PluginReleasePublishDistribution | Unset = PluginReleasePublishDistribution.APP_ONLY
    requires_wp: str | Unset = UNSET
    requires_php: str | Unset = UNSET
    tested_wp: str | Unset = UNSET
    changelog: str | Unset = UNSET
    homepage: str | Unset = UNSET
    make_current: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        slug = self.slug

        name = self.name

        version = self.version

        package_sha256 = self.package_sha256

        package_base64 = self.package_base64

        kind: str | Unset = UNSET
        if not isinstance(self.kind, Unset):
            kind = self.kind.value

        distribution: str | Unset = UNSET
        if not isinstance(self.distribution, Unset):
            distribution = self.distribution.value

        requires_wp = self.requires_wp

        requires_php = self.requires_php

        tested_wp = self.tested_wp

        changelog = self.changelog

        homepage = self.homepage

        make_current = self.make_current

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "slug": slug,
                "name": name,
                "version": version,
                "package_sha256": package_sha256,
                "package_base64": package_base64,
            }
        )
        if kind is not UNSET:
            field_dict["kind"] = kind
        if distribution is not UNSET:
            field_dict["distribution"] = distribution
        if requires_wp is not UNSET:
            field_dict["requires_wp"] = requires_wp
        if requires_php is not UNSET:
            field_dict["requires_php"] = requires_php
        if tested_wp is not UNSET:
            field_dict["tested_wp"] = tested_wp
        if changelog is not UNSET:
            field_dict["changelog"] = changelog
        if homepage is not UNSET:
            field_dict["homepage"] = homepage
        if make_current is not UNSET:
            field_dict["make_current"] = make_current

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        version = d.pop("version")

        package_sha256 = d.pop("package_sha256")

        package_base64 = d.pop("package_base64")

        _kind = d.pop("kind", UNSET)
        kind: PluginReleasePublishKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = PluginReleasePublishKind(_kind)

        _distribution = d.pop("distribution", UNSET)
        distribution: PluginReleasePublishDistribution | Unset
        if isinstance(_distribution, Unset):
            distribution = UNSET
        else:
            distribution = PluginReleasePublishDistribution(_distribution)

        requires_wp = d.pop("requires_wp", UNSET)

        requires_php = d.pop("requires_php", UNSET)

        tested_wp = d.pop("tested_wp", UNSET)

        changelog = d.pop("changelog", UNSET)

        homepage = d.pop("homepage", UNSET)

        make_current = d.pop("make_current", UNSET)

        plugin_release_publish = cls(
            slug=slug,
            name=name,
            version=version,
            package_sha256=package_sha256,
            package_base64=package_base64,
            kind=kind,
            distribution=distribution,
            requires_wp=requires_wp,
            requires_php=requires_php,
            tested_wp=tested_wp,
            changelog=changelog,
            homepage=homepage,
            make_current=make_current,
        )

        return plugin_release_publish
