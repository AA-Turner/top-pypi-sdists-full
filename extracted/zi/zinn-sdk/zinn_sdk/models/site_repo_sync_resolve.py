from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_repo_sync_resolve_keep import SiteRepoSyncResolveKeep

T = TypeVar("T", bound="SiteRepoSyncResolve")


@_attrs_define
class SiteRepoSyncResolve:
    """
    Attributes:
        keep (SiteRepoSyncResolveKeep): `site` keeps this site's files and commits them on top of the repository's
            current tip. `repository` discards the unsynced changes on our side and takes the repository's version —
            destructive, and offered only after the customer has been shown both commits.
    """

    keep: SiteRepoSyncResolveKeep
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        keep = self.keep.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "keep": keep,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        keep = SiteRepoSyncResolveKeep(d.pop("keep"))

        site_repo_sync_resolve = cls(
            keep=keep,
        )

        site_repo_sync_resolve.additional_properties = d
        return site_repo_sync_resolve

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
