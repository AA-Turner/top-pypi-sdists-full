from __future__ import annotations

from collections.abc import Mapping
from io import BytesIO
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from .. import types
from ..types import UNSET, File, Unset

T = TypeVar("T", bound="BulkSiteImportUpload")


@_attrs_define
class BulkSiteImportUpload:
    """
    Attributes:
        file (File):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        product_line (str | Unset):
        defaults (str | Unset): `BulkSiteImportDefaults` as a JSON string.
        note (str | Unset):
    """

    file: File
    org_id: UUID | Unset = UNSET
    product_line: str | Unset = UNSET
    defaults: str | Unset = UNSET
    note: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        file = self.file.to_tuple()

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        product_line = self.product_line

        defaults = self.defaults

        note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "file": file,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if defaults is not UNSET:
            field_dict["defaults"] = defaults
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    def to_multipart(self) -> types.RequestFiles:
        files: types.RequestFiles = []

        files.append(("file", self.file.to_tuple()))

        if not isinstance(self.org_id, Unset):
            files.append(("org_id", (None, str(self.org_id), "text/plain")))

        if not isinstance(self.product_line, Unset):
            files.append(("product_line", (None, str(self.product_line).encode(), "text/plain")))

        if not isinstance(self.defaults, Unset):
            files.append(("defaults", (None, str(self.defaults).encode(), "text/plain")))

        if not isinstance(self.note, Unset):
            files.append(("note", (None, str(self.note).encode(), "text/plain")))

        for prop_name, prop in self.additional_properties.items():
            files.append((prop_name, (None, str(prop).encode(), "text/plain")))

        return files

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        file = File(payload=BytesIO(d.pop("file")))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        product_line = d.pop("product_line", UNSET)

        defaults = d.pop("defaults", UNSET)

        note = d.pop("note", UNSET)

        bulk_site_import_upload = cls(
            file=file,
            org_id=org_id,
            product_line=product_line,
            defaults=defaults,
            note=note,
        )

        bulk_site_import_upload.additional_properties = d
        return bulk_site_import_upload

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
