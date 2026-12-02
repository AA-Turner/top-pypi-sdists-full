from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.bulk_site_import_template_columns_item import BulkSiteImportTemplateColumnsItem


T = TypeVar("T", bound="BulkSiteImportTemplate")


@_attrs_define
class BulkSiteImportTemplate:
    """
    Attributes:
        columns (list[BulkSiteImportTemplateColumnsItem]):
        example_csv (str):
        max_file_bytes (int):
        cdn_own_value (str | Unset): The `cdn` value meaning "my own connected CDN account" (named in `cdn_account`).
    """

    columns: list[BulkSiteImportTemplateColumnsItem]
    example_csv: str
    max_file_bytes: int
    cdn_own_value: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        columns = []
        for columns_item_data in self.columns:
            columns_item = columns_item_data.to_dict()
            columns.append(columns_item)

        example_csv = self.example_csv

        max_file_bytes = self.max_file_bytes

        cdn_own_value = self.cdn_own_value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "columns": columns,
                "example_csv": example_csv,
                "max_file_bytes": max_file_bytes,
            }
        )
        if cdn_own_value is not UNSET:
            field_dict["cdn_own_value"] = cdn_own_value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_site_import_template_columns_item import BulkSiteImportTemplateColumnsItem  # noqa: PLC0415

        d = dict(src_dict)
        columns = []
        _columns = d.pop("columns")
        for columns_item_data in _columns:
            columns_item = BulkSiteImportTemplateColumnsItem.from_dict(columns_item_data)

            columns.append(columns_item)

        example_csv = d.pop("example_csv")

        max_file_bytes = d.pop("max_file_bytes")

        cdn_own_value = d.pop("cdn_own_value", UNSET)

        bulk_site_import_template = cls(
            columns=columns,
            example_csv=example_csv,
            max_file_bytes=max_file_bytes,
            cdn_own_value=cdn_own_value,
        )

        bulk_site_import_template.additional_properties = d
        return bulk_site_import_template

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
