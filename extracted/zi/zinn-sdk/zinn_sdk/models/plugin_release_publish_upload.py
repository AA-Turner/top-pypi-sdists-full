from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar

from attrs import define as _attrs_define

from .. import types
from ..models.plugin_release_publish_upload_distribution import PluginReleasePublishUploadDistribution
from ..models.plugin_release_publish_upload_kind import PluginReleasePublishUploadKind
from ..types import UNSET, File, Unset

T = TypeVar("T", bound="PluginReleasePublishUpload")


@_attrs_define
class PluginReleasePublishUpload:
    """The same release as `PluginReleasePublish`, with the zip as a FILE part rather than base64 (Q146). This is the door
    with no practical ceiling: the part is streamed to a temporary file and never counted against the JSON body cap.

        Attributes:
            slug (str):
            name (str):
            version (str):
            package_sha256 (str): The digest you assert the archive has; refused unless the bytes match.
            package (File): The plugin zip, **up to 128 MB** — four times the 32 MB Freemius accepts for any plugin we
                build. Streamed to disk as it arrives; one byte over is refused `413`.
            kind (PluginReleasePublishUploadKind | Unset):  Default: PluginReleasePublishUploadKind.WORDPRESS_PLUGIN.
            distribution (PluginReleasePublishUploadDistribution | Unset):  Default:
                PluginReleasePublishUploadDistribution.APP_ONLY.
            requires_wp (str | Unset):
            requires_php (str | Unset):
            tested_wp (str | Unset):
            changelog (str | Unset):
            homepage (str | Unset):
            make_current (bool | Unset):  Default: False.
    """

    slug: str
    name: str
    version: str
    package_sha256: str
    package: File
    kind: PluginReleasePublishUploadKind | Unset = PluginReleasePublishUploadKind.WORDPRESS_PLUGIN
    distribution: PluginReleasePublishUploadDistribution | Unset = PluginReleasePublishUploadDistribution.APP_ONLY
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

        package = self.package.to_tuple()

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
                "package": package,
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

    def to_multipart(self) -> types.RequestFiles:
        files: types.RequestFiles = []

        files.append(("slug", (None, str(self.slug).encode(), "text/plain")))

        files.append(("name", (None, str(self.name).encode(), "text/plain")))

        files.append(("version", (None, str(self.version).encode(), "text/plain")))

        files.append(("package_sha256", (None, str(self.package_sha256).encode(), "text/plain")))

        files.append(("package", self.package.to_tuple()))

        if not isinstance(self.kind, Unset):
            files.append(("kind", (None, str(self.kind.value).encode(), "text/plain")))

        if not isinstance(self.distribution, Unset):
            files.append(("distribution", (None, str(self.distribution.value).encode(), "text/plain")))

        if not isinstance(self.requires_wp, Unset):
            files.append(("requires_wp", (None, str(self.requires_wp).encode(), "text/plain")))

        if not isinstance(self.requires_php, Unset):
            files.append(("requires_php", (None, str(self.requires_php).encode(), "text/plain")))

        if not isinstance(self.tested_wp, Unset):
            files.append(("tested_wp", (None, str(self.tested_wp).encode(), "text/plain")))

        if not isinstance(self.changelog, Unset):
            files.append(("changelog", (None, str(self.changelog).encode(), "text/plain")))

        if not isinstance(self.homepage, Unset):
            files.append(("homepage", (None, str(self.homepage).encode(), "text/plain")))

        if not isinstance(self.make_current, Unset):
            files.append(("make_current", (None, str(self.make_current).encode(), "text/plain")))

        return files

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        slug = d.pop("slug")

        name = d.pop("name")

        version = d.pop("version")

        package_sha256 = d.pop("package_sha256")

        package = File(payload=BytesIO(d.pop("package")))

        _kind = d.pop("kind", UNSET)
        kind: PluginReleasePublishUploadKind | Unset
        if isinstance(_kind, Unset):
            kind = UNSET
        else:
            kind = PluginReleasePublishUploadKind(_kind)

        _distribution = d.pop("distribution", UNSET)
        distribution: PluginReleasePublishUploadDistribution | Unset
        if isinstance(_distribution, Unset):
            distribution = UNSET
        else:
            distribution = PluginReleasePublishUploadDistribution(_distribution)

        requires_wp = d.pop("requires_wp", UNSET)

        requires_php = d.pop("requires_php", UNSET)

        tested_wp = d.pop("tested_wp", UNSET)

        changelog = d.pop("changelog", UNSET)

        homepage = d.pop("homepage", UNSET)

        make_current = d.pop("make_current", UNSET)

        plugin_release_publish_upload = cls(
            slug=slug,
            name=name,
            version=version,
            package_sha256=package_sha256,
            package=package,
            kind=kind,
            distribution=distribution,
            requires_wp=requires_wp,
            requires_php=requires_php,
            tested_wp=tested_wp,
            changelog=changelog,
            homepage=homepage,
            make_current=make_current,
        )

        return plugin_release_publish_upload
