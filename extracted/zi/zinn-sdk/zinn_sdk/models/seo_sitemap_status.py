from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoSitemapStatus")


@_attrs_define
class SeoSitemapStatus:
    """
    Attributes:
        path (str):
        warnings (int):
        errors (int):
        submitted (int): Addresses Google read from it.
        last_submitted (str | Unset):
        last_downloaded (str | Unset):
        pending (bool | Unset):
        is_index (bool | Unset):
    """

    path: str
    warnings: int
    errors: int
    submitted: int
    last_submitted: str | Unset = UNSET
    last_downloaded: str | Unset = UNSET
    pending: bool | Unset = UNSET
    is_index: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        path = self.path

        warnings = self.warnings

        errors = self.errors

        submitted = self.submitted

        last_submitted = self.last_submitted

        last_downloaded = self.last_downloaded

        pending = self.pending

        is_index = self.is_index

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "path": path,
                "warnings": warnings,
                "errors": errors,
                "submitted": submitted,
            }
        )
        if last_submitted is not UNSET:
            field_dict["last_submitted"] = last_submitted
        if last_downloaded is not UNSET:
            field_dict["last_downloaded"] = last_downloaded
        if pending is not UNSET:
            field_dict["pending"] = pending
        if is_index is not UNSET:
            field_dict["is_index"] = is_index

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        path = d.pop("path")

        warnings = d.pop("warnings")

        errors = d.pop("errors")

        submitted = d.pop("submitted")

        last_submitted = d.pop("last_submitted", UNSET)

        last_downloaded = d.pop("last_downloaded", UNSET)

        pending = d.pop("pending", UNSET)

        is_index = d.pop("is_index", UNSET)

        seo_sitemap_status = cls(
            path=path,
            warnings=warnings,
            errors=errors,
            submitted=submitted,
            last_submitted=last_submitted,
            last_downloaded=last_downloaded,
            pending=pending,
            is_index=is_index,
        )

        seo_sitemap_status.additional_properties = d
        return seo_sitemap_status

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
