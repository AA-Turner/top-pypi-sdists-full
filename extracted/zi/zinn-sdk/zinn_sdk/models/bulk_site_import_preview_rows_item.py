from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.bulk_site_import_row_error import BulkSiteImportRowError


T = TypeVar("T", bound="BulkSiteImportPreviewRowsItem")


@_attrs_define
class BulkSiteImportPreviewRowsItem:
    """
    Attributes:
        row (int):
        domain (str):
        name (str):
        site_type (str):
        product_line (str):
        cdn (str): The row's CDN vendor, `own` for the customer's own account, or empty for the line default.
        errors (list[BulkSiteImportRowError]):
        title (str | Unset):
    """

    row: int
    domain: str
    name: str
    site_type: str
    product_line: str
    cdn: str
    errors: list[BulkSiteImportRowError]
    title: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        row = self.row

        domain = self.domain

        name = self.name

        site_type = self.site_type

        product_line = self.product_line

        cdn = self.cdn

        errors = []
        for errors_item_data in self.errors:
            errors_item = errors_item_data.to_dict()
            errors.append(errors_item)

        title = self.title

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "row": row,
                "domain": domain,
                "name": name,
                "site_type": site_type,
                "product_line": product_line,
                "cdn": cdn,
                "errors": errors,
            }
        )
        if title is not UNSET:
            field_dict["title"] = title

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_site_import_row_error import BulkSiteImportRowError  # noqa: PLC0415

        d = dict(src_dict)
        row = d.pop("row")

        domain = d.pop("domain")

        name = d.pop("name")

        site_type = d.pop("site_type")

        product_line = d.pop("product_line")

        cdn = d.pop("cdn")

        errors = []
        _errors = d.pop("errors")
        for errors_item_data in _errors:
            errors_item = BulkSiteImportRowError.from_dict(errors_item_data)

            errors.append(errors_item)

        title = d.pop("title", UNSET)

        bulk_site_import_preview_rows_item = cls(
            row=row,
            domain=domain,
            name=name,
            site_type=site_type,
            product_line=product_line,
            cdn=cdn,
            errors=errors,
            title=title,
        )

        bulk_site_import_preview_rows_item.additional_properties = d
        return bulk_site_import_preview_rows_item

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
