from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="BulkSiteImportPreviewQuotaItem")


@_attrs_define
class BulkSiteImportPreviewQuotaItem:
    """
    Attributes:
        product_line (str):
        rows (int):
        remaining (int | None): `null` = unlimited.
        enough (bool):
    """

    product_line: str
    rows: int
    remaining: int | None
    enough: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        product_line = self.product_line

        rows = self.rows

        remaining: int | None
        remaining = self.remaining

        enough = self.enough

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "product_line": product_line,
                "rows": rows,
                "remaining": remaining,
                "enough": enough,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        product_line = d.pop("product_line")

        rows = d.pop("rows")

        def _parse_remaining(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        remaining = _parse_remaining(d.pop("remaining"))

        enough = d.pop("enough")

        bulk_site_import_preview_quota_item = cls(
            product_line=product_line,
            rows=rows,
            remaining=remaining,
            enough=enough,
        )

        bulk_site_import_preview_quota_item.additional_properties = d
        return bulk_site_import_preview_quota_item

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
