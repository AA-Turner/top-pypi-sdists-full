from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.site_file_result_entries_item import SiteFileResultEntriesItem
    from ..models.site_file_result_versions_item import SiteFileResultVersionsItem


T = TypeVar("T", bound="SiteFileResult")


@_attrs_define
class SiteFileResult:
    """A folder listing, or a file read, write or delete.

    Attributes:
        ok (bool):
        error (str | Unset):
        path (str | Unset):
        entries (list[SiteFileResultEntriesItem] | Unset):
        truncated (bool | Unset):
        content (str | Unset):
        bytes_ (int | Unset):
        sha256 (str | Unset):
        backup (str | Unset): Where the previous file was copied, on a write.
        versions (list[SiteFileResultVersionsItem] | Unset): The saved previous versions of one file, newest first
            (`listSiteFileVersions`).
        mode (str | Unset): The permission now on disk, after a `putSiteFileMode`.
        version (str | Unset): The version `deleteSiteFile` kept, or the one `deleteSiteFileVersion` removed.
        restored_from (str | Unset): The version a restore put back.
    """

    ok: bool
    error: str | Unset = UNSET
    path: str | Unset = UNSET
    entries: list[SiteFileResultEntriesItem] | Unset = UNSET
    truncated: bool | Unset = UNSET
    content: str | Unset = UNSET
    bytes_: int | Unset = UNSET
    sha256: str | Unset = UNSET
    backup: str | Unset = UNSET
    versions: list[SiteFileResultVersionsItem] | Unset = UNSET
    mode: str | Unset = UNSET
    version: str | Unset = UNSET
    restored_from: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ok = self.ok

        error = self.error

        path = self.path

        entries: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.entries, Unset):
            entries = []
            for entries_item_data in self.entries:
                entries_item = entries_item_data.to_dict()
                entries.append(entries_item)

        truncated = self.truncated

        content = self.content

        bytes_ = self.bytes_

        sha256 = self.sha256

        backup = self.backup

        versions: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.versions, Unset):
            versions = []
            for versions_item_data in self.versions:
                versions_item = versions_item_data.to_dict()
                versions.append(versions_item)

        mode = self.mode

        version = self.version

        restored_from = self.restored_from

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ok": ok,
            }
        )
        if error is not UNSET:
            field_dict["error"] = error
        if path is not UNSET:
            field_dict["path"] = path
        if entries is not UNSET:
            field_dict["entries"] = entries
        if truncated is not UNSET:
            field_dict["truncated"] = truncated
        if content is not UNSET:
            field_dict["content"] = content
        if bytes_ is not UNSET:
            field_dict["bytes"] = bytes_
        if sha256 is not UNSET:
            field_dict["sha256"] = sha256
        if backup is not UNSET:
            field_dict["backup"] = backup
        if versions is not UNSET:
            field_dict["versions"] = versions
        if mode is not UNSET:
            field_dict["mode"] = mode
        if version is not UNSET:
            field_dict["version"] = version
        if restored_from is not UNSET:
            field_dict["restored_from"] = restored_from

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_file_result_entries_item import SiteFileResultEntriesItem  # noqa: PLC0415
        from ..models.site_file_result_versions_item import SiteFileResultVersionsItem  # noqa: PLC0415

        d = dict(src_dict)
        ok = d.pop("ok")

        error = d.pop("error", UNSET)

        path = d.pop("path", UNSET)

        _entries = d.pop("entries", UNSET)
        entries: list[SiteFileResultEntriesItem] | Unset = UNSET
        if _entries is not UNSET:
            entries = []
            for entries_item_data in _entries:
                entries_item = SiteFileResultEntriesItem.from_dict(entries_item_data)

                entries.append(entries_item)

        truncated = d.pop("truncated", UNSET)

        content = d.pop("content", UNSET)

        bytes_ = d.pop("bytes", UNSET)

        sha256 = d.pop("sha256", UNSET)

        backup = d.pop("backup", UNSET)

        _versions = d.pop("versions", UNSET)
        versions: list[SiteFileResultVersionsItem] | Unset = UNSET
        if _versions is not UNSET:
            versions = []
            for versions_item_data in _versions:
                versions_item = SiteFileResultVersionsItem.from_dict(versions_item_data)

                versions.append(versions_item)

        mode = d.pop("mode", UNSET)

        version = d.pop("version", UNSET)

        restored_from = d.pop("restored_from", UNSET)

        site_file_result = cls(
            ok=ok,
            error=error,
            path=path,
            entries=entries,
            truncated=truncated,
            content=content,
            bytes_=bytes_,
            sha256=sha256,
            backup=backup,
            versions=versions,
            mode=mode,
            version=version,
            restored_from=restored_from,
        )

        site_file_result.additional_properties = d
        return site_file_result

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
