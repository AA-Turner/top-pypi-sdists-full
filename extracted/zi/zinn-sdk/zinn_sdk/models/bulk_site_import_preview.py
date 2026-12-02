from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.bulk_site_import_preview_file_error_type_1 import BulkSiteImportPreviewFileErrorType1
from ..models.bulk_site_import_preview_file_error_type_2_type_1 import BulkSiteImportPreviewFileErrorType2Type1
from ..models.bulk_site_import_preview_file_error_type_3_type_1 import BulkSiteImportPreviewFileErrorType3Type1

if TYPE_CHECKING:
    from ..models.bulk_site_import_preview_quota_item import BulkSiteImportPreviewQuotaItem
    from ..models.bulk_site_import_preview_rows_item import BulkSiteImportPreviewRowsItem


T = TypeVar("T", bound="BulkSiteImportPreview")


@_attrs_define
class BulkSiteImportPreview:
    """
    Attributes:
        rows (list[BulkSiteImportPreviewRowsItem]):
        total (int):
        valid (int):
        invalid (int):
        quota (list[BulkSiteImportPreviewQuotaItem]):
        file_error (BulkSiteImportPreviewFileErrorType1 | BulkSiteImportPreviewFileErrorType2Type1 |
            BulkSiteImportPreviewFileErrorType3Type1 | None):
    """

    rows: list[BulkSiteImportPreviewRowsItem]
    total: int
    valid: int
    invalid: int
    quota: list[BulkSiteImportPreviewQuotaItem]
    file_error: (
        BulkSiteImportPreviewFileErrorType1
        | BulkSiteImportPreviewFileErrorType2Type1
        | BulkSiteImportPreviewFileErrorType3Type1
        | None
    )
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        total = self.total

        valid = self.valid

        invalid = self.invalid

        quota = []
        for quota_item_data in self.quota:
            quota_item = quota_item_data.to_dict()
            quota.append(quota_item)

        file_error: None | str
        if isinstance(self.file_error, BulkSiteImportPreviewFileErrorType1):
            file_error = self.file_error.value
        elif isinstance(self.file_error, BulkSiteImportPreviewFileErrorType2Type1):
            file_error = self.file_error.value
        elif isinstance(self.file_error, BulkSiteImportPreviewFileErrorType3Type1):
            file_error = self.file_error.value
        else:
            file_error = self.file_error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rows": rows,
                "total": total,
                "valid": valid,
                "invalid": invalid,
                "quota": quota,
                "file_error": file_error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.bulk_site_import_preview_quota_item import BulkSiteImportPreviewQuotaItem  # noqa: PLC0415
        from ..models.bulk_site_import_preview_rows_item import BulkSiteImportPreviewRowsItem  # noqa: PLC0415

        d = dict(src_dict)
        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = BulkSiteImportPreviewRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        total = d.pop("total")

        valid = d.pop("valid")

        invalid = d.pop("invalid")

        quota = []
        _quota = d.pop("quota")
        for quota_item_data in _quota:
            quota_item = BulkSiteImportPreviewQuotaItem.from_dict(quota_item_data)

            quota.append(quota_item)

        def _parse_file_error(
            data: object,
        ) -> (
            BulkSiteImportPreviewFileErrorType1
            | BulkSiteImportPreviewFileErrorType2Type1
            | BulkSiteImportPreviewFileErrorType3Type1
            | None
        ):
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                file_error_type_1 = BulkSiteImportPreviewFileErrorType1(data)

                return file_error_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                file_error_type_2_type_1 = BulkSiteImportPreviewFileErrorType2Type1(data)

                return file_error_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                file_error_type_3_type_1 = BulkSiteImportPreviewFileErrorType3Type1(data)

                return file_error_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                BulkSiteImportPreviewFileErrorType1
                | BulkSiteImportPreviewFileErrorType2Type1
                | BulkSiteImportPreviewFileErrorType3Type1
                | None,
                data,
            )

        file_error = _parse_file_error(d.pop("file_error"))

        bulk_site_import_preview = cls(
            rows=rows,
            total=total,
            valid=valid,
            invalid=invalid,
            quota=quota,
            file_error=file_error,
        )

        bulk_site_import_preview.additional_properties = d
        return bulk_site_import_preview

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
