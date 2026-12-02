from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cleaner_item_cat import SiteCleanerItemCat
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCleanerItem")


@_attrs_define
class SiteCleanerItem:
    """One thing the Site Cleaner could remove (from a scan).

    Attributes:
        id (str): Stable item id, e.g. `db:revisions`, `plugin:<slug>`.
        cat (SiteCleanerItemCat):
        name (str):
        detail (str | Unset):
        mb (float | Unset): Approximate size in MB.
        files (int | Unset):
        rows (int | Unset):
        default (bool | Unset): Ticked by default (a scheduled clean removes it).
        paths (list[str] | Unset): Files and folders (relative to the site folder) that go with it, first 50.
    """

    id: str
    cat: SiteCleanerItemCat
    name: str
    detail: str | Unset = UNSET
    mb: float | Unset = UNSET
    files: int | Unset = UNSET
    rows: int | Unset = UNSET
    default: bool | Unset = UNSET
    paths: list[str] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        cat = self.cat.value

        name = self.name

        detail = self.detail

        mb = self.mb

        files = self.files

        rows = self.rows

        default = self.default

        paths: list[str] | Unset = UNSET
        if not isinstance(self.paths, Unset):
            paths = self.paths

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "cat": cat,
                "name": name,
            }
        )
        if detail is not UNSET:
            field_dict["detail"] = detail
        if mb is not UNSET:
            field_dict["mb"] = mb
        if files is not UNSET:
            field_dict["files"] = files
        if rows is not UNSET:
            field_dict["rows"] = rows
        if default is not UNSET:
            field_dict["default"] = default
        if paths is not UNSET:
            field_dict["paths"] = paths

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        cat = SiteCleanerItemCat(d.pop("cat"))

        name = d.pop("name")

        detail = d.pop("detail", UNSET)

        mb = d.pop("mb", UNSET)

        files = d.pop("files", UNSET)

        rows = d.pop("rows", UNSET)

        default = d.pop("default", UNSET)

        paths = cast(list[str], d.pop("paths", UNSET))

        site_cleaner_item = cls(
            id=id,
            cat=cat,
            name=name,
            detail=detail,
            mb=mb,
            files=files,
            rows=rows,
            default=default,
            paths=paths,
        )

        site_cleaner_item.additional_properties = d
        return site_cleaner_item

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
