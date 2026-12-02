from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_report_rows_fields_item import AdsReportRowsFieldsItem
    from ..models.ads_report_rows_rows_item import AdsReportRowsRowsItem


T = TypeVar("T", bound="AdsReportRows")


@_attrs_define
class AdsReportRows:
    """
    Attributes:
        fields (list[AdsReportRowsFieldsItem]):
        start (datetime.date):
        end (datetime.date):
        next_offset (int | None):
        rows (list[AdsReportRowsRowsItem]):
    """

    fields: list[AdsReportRowsFieldsItem]
    start: datetime.date
    end: datetime.date
    next_offset: int | None
    rows: list[AdsReportRowsRowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        fields = []
        for fields_item_data in self.fields:
            fields_item = fields_item_data.to_dict()
            fields.append(fields_item)

        start = self.start.isoformat()

        end = self.end.isoformat()

        next_offset: int | None
        next_offset = self.next_offset

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "fields": fields,
                "start": start,
                "end": end,
                "next_offset": next_offset,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_report_rows_fields_item import AdsReportRowsFieldsItem  # noqa: PLC0415
        from ..models.ads_report_rows_rows_item import AdsReportRowsRowsItem  # noqa: PLC0415

        d = dict(src_dict)
        fields = []
        _fields = d.pop("fields")
        for fields_item_data in _fields:
            fields_item = AdsReportRowsFieldsItem.from_dict(fields_item_data)

            fields.append(fields_item)

        start = datetime.date.fromisoformat(d.pop("start"))

        end = datetime.date.fromisoformat(d.pop("end"))

        def _parse_next_offset(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        next_offset = _parse_next_offset(d.pop("next_offset"))

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = AdsReportRowsRowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        ads_report_rows = cls(
            fields=fields,
            start=start,
            end=end,
            next_offset=next_offset,
            rows=rows,
        )

        ads_report_rows.additional_properties = d
        return ads_report_rows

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
