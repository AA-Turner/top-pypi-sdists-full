from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.plugin_release_distribution import PluginReleaseDistribution
from ..models.plugin_release_kind import PluginReleaseKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminPluginRelease")


@_attrs_define
class AdminPluginRelease:
    """The same release as staff see it, with its id and who published it.

    Attributes:
        kind (PluginReleaseKind): What this is, and therefore where it is installed. `wordpress_plugin` goes in `wp-
            content/plugins`; `whmcs_module` in a WHMCS install's `modules/servers/`; `hostbill_module` in
            `includes/modules/Hosting/`; `generic_client` is a single PHP file you drop into your own billing system.

            ⛔ The `requires_wp` and `tested_wp` fields are empty on everything that is not a `wordpress_plugin` — they are
            WordPress header fields and mean nothing to a billing panel. `requires_php` is meaningful for all four.
        slug (str): The archive's directory name, e.g. `zinn-cache` or `zinn-whmcs`.
        name (str):
        version (str):
        package_sha256 (str): Lowercase hex SHA-256 of the archive. The value `downloadPlugin` returns in `X-Zinn-
            Package-SHA256`, and the one the plugin's own updater checks a download against before WordPress installs it.
        package_bytes (int):
        requires_wp (str | Unset):
        requires_php (str | Unset):
        tested_wp (str | Unset): The WordPress version this release was installed and activated against before it was
            published — a real test on a real install, not an estimate. Empty means we have not stated one; it does not mean
            "any version".
        changelog (str | Unset):
        homepage (str | Unset):
        distribution (PluginReleaseDistribution | Unset): Who may download this plugin. `public` — anyone, no account
            needed, and it is also listed on https://zinndigital.com/wordpress-plugins. `app-only` — signed-in customers
            only; it is absent from this catalogue entirely for an anonymous caller, and `downloadPlugin` answers 404 rather
            than 403 so the endpoint is not an oracle for what we publish privately. Sites we host receive updates for both.
        published_at (datetime.datetime | Unset):
        id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        is_current (bool | Unset): Whether this is the version installed sites are offered.
        published_by (str | Unset):
    """

    kind: PluginReleaseKind
    slug: str
    name: str
    version: str
    package_sha256: str
    package_bytes: int
    requires_wp: str | Unset = UNSET
    requires_php: str | Unset = UNSET
    tested_wp: str | Unset = UNSET
    changelog: str | Unset = UNSET
    homepage: str | Unset = UNSET
    distribution: PluginReleaseDistribution | Unset = UNSET
    published_at: datetime.datetime | Unset = UNSET
    id: UUID | Unset = UNSET
    is_current: bool | Unset = UNSET
    published_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        slug = self.slug

        name = self.name

        version = self.version

        package_sha256 = self.package_sha256

        package_bytes = self.package_bytes

        requires_wp = self.requires_wp

        requires_php = self.requires_php

        tested_wp = self.tested_wp

        changelog = self.changelog

        homepage = self.homepage

        distribution: str | Unset = UNSET
        if not isinstance(self.distribution, Unset):
            distribution = self.distribution.value

        published_at: str | Unset = UNSET
        if not isinstance(self.published_at, Unset):
            published_at = self.published_at.isoformat()

        id: str | Unset = UNSET
        if not isinstance(self.id, Unset):
            id = str(self.id)

        is_current = self.is_current

        published_by = self.published_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "slug": slug,
                "name": name,
                "version": version,
                "package_sha256": package_sha256,
                "package_bytes": package_bytes,
            }
        )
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
        if distribution is not UNSET:
            field_dict["distribution"] = distribution
        if published_at is not UNSET:
            field_dict["published_at"] = published_at
        if id is not UNSET:
            field_dict["id"] = id
        if is_current is not UNSET:
            field_dict["is_current"] = is_current
        if published_by is not UNSET:
            field_dict["published_by"] = published_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = PluginReleaseKind(d.pop("kind"))

        slug = d.pop("slug")

        name = d.pop("name")

        version = d.pop("version")

        package_sha256 = d.pop("package_sha256")

        package_bytes = d.pop("package_bytes")

        requires_wp = d.pop("requires_wp", UNSET)

        requires_php = d.pop("requires_php", UNSET)

        tested_wp = d.pop("tested_wp", UNSET)

        changelog = d.pop("changelog", UNSET)

        homepage = d.pop("homepage", UNSET)

        _distribution = d.pop("distribution", UNSET)
        distribution: PluginReleaseDistribution | Unset
        if isinstance(_distribution, Unset):
            distribution = UNSET
        else:
            distribution = PluginReleaseDistribution(_distribution)

        _published_at = d.pop("published_at", UNSET)
        published_at: datetime.datetime | Unset
        if isinstance(_published_at, Unset):
            published_at = UNSET
        else:
            published_at = datetime.datetime.fromisoformat(_published_at)

        _id = d.pop("id", UNSET)
        id: UUID | Unset
        if isinstance(_id, Unset):
            id = UNSET
        else:
            id = UUID(_id)

        is_current = d.pop("is_current", UNSET)

        published_by = d.pop("published_by", UNSET)

        admin_plugin_release = cls(
            kind=kind,
            slug=slug,
            name=name,
            version=version,
            package_sha256=package_sha256,
            package_bytes=package_bytes,
            requires_wp=requires_wp,
            requires_php=requires_php,
            tested_wp=tested_wp,
            changelog=changelog,
            homepage=homepage,
            distribution=distribution,
            published_at=published_at,
            id=id,
            is_current=is_current,
            published_by=published_by,
        )

        admin_plugin_release.additional_properties = d
        return admin_plugin_release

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
