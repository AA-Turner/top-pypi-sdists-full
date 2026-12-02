from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="PluginVersion")


@_attrs_define
class PluginVersion:
    """One downloadable version of a plugin.

    Attributes:
        version (str):  Example: 1.1.2.
        line (str): The WordPress-style major version (`x.y`) this release belongs to. Example: 1.1.
        is_current (bool):
        published_at (datetime.datetime):
        requires_wp (str):
        requires_php (str):
        tested_wp (str): The WordPress version this release was installed and activated against before it was published.
            Empty means not stated, never "any version".
        package_sha256 (str): Lowercase hex SHA-256 of this version's archive — the value `downloadPlugin` returns in
            `X-Zinn-Package-SHA256` when asked for this `version`.
        package_bytes (int):
        changelog_url (None | str): Where this release's own notes say its changes are described. `null` when the
            release names nowhere — never a URL guessed from the slug.
    """

    version: str
    line: str
    is_current: bool
    published_at: datetime.datetime
    requires_wp: str
    requires_php: str
    tested_wp: str
    package_sha256: str
    package_bytes: int
    changelog_url: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        version = self.version

        line = self.line

        is_current = self.is_current

        published_at = self.published_at.isoformat()

        requires_wp = self.requires_wp

        requires_php = self.requires_php

        tested_wp = self.tested_wp

        package_sha256 = self.package_sha256

        package_bytes = self.package_bytes

        changelog_url: None | str
        changelog_url = self.changelog_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "version": version,
                "line": line,
                "is_current": is_current,
                "published_at": published_at,
                "requires_wp": requires_wp,
                "requires_php": requires_php,
                "tested_wp": tested_wp,
                "package_sha256": package_sha256,
                "package_bytes": package_bytes,
                "changelog_url": changelog_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        version = d.pop("version")

        line = d.pop("line")

        is_current = d.pop("is_current")

        published_at = datetime.datetime.fromisoformat(d.pop("published_at"))

        requires_wp = d.pop("requires_wp")

        requires_php = d.pop("requires_php")

        tested_wp = d.pop("tested_wp")

        package_sha256 = d.pop("package_sha256")

        package_bytes = d.pop("package_bytes")

        def _parse_changelog_url(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        changelog_url = _parse_changelog_url(d.pop("changelog_url"))

        plugin_version = cls(
            version=version,
            line=line,
            is_current=is_current,
            published_at=published_at,
            requires_wp=requires_wp,
            requires_php=requires_php,
            tested_wp=tested_wp,
            package_sha256=package_sha256,
            package_bytes=package_bytes,
            changelog_url=changelog_url,
        )

        plugin_version.additional_properties = d
        return plugin_version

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
