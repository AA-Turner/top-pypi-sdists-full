from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_site_import_row_error_code import BulkSiteImportRowErrorCode

T = TypeVar("T", bound="BulkSiteImportRowError")


@_attrs_define
class BulkSiteImportRowError:
    """
    Attributes:
        column (str):
        code (BulkSiteImportRowErrorCode):
    """

    column: str
    code: BulkSiteImportRowErrorCode
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        column = self.column

        code = self.code.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "column": column,
                "code": code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        column = d.pop("column")

        code = BulkSiteImportRowErrorCode(d.pop("code"))

        bulk_site_import_row_error = cls(
            column=column,
            code=code,
        )

        bulk_site_import_row_error.additional_properties = d
        return bulk_site_import_row_error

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
