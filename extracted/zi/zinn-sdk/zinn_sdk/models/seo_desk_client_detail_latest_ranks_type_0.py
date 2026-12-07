from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_desk_client_detail_latest_ranks_type_0_rows_item import (
        SeoDeskClientDetailLatestRanksType0RowsItem,
    )


T = TypeVar("T", bound="SeoDeskClientDetailLatestRanksType0")


@_attrs_define
class SeoDeskClientDetailLatestRanksType0:
    """The positions frozen into the newest ready report, one row per keyword per search engine (Google, plus Bing or Naver
    when the client is tracked there). `null` until a report is ready. Read from the report, never a new (billed) check.

        Attributes:
            month_no (int):
            built_at (datetime.datetime | None):
            rows (list[SeoDeskClientDetailLatestRanksType0RowsItem]):
    """

    month_no: int
    built_at: datetime.datetime | None
    rows: list[SeoDeskClientDetailLatestRanksType0RowsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        month_no = self.month_no

        built_at: None | str
        if isinstance(self.built_at, datetime.datetime):
            built_at = self.built_at.isoformat()
        else:
            built_at = self.built_at

        rows = []
        for rows_item_data in self.rows:
            rows_item = rows_item_data.to_dict()
            rows.append(rows_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "month_no": month_no,
                "built_at": built_at,
                "rows": rows,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_desk_client_detail_latest_ranks_type_0_rows_item import (
            SeoDeskClientDetailLatestRanksType0RowsItem,  # noqa: PLC0415
        )

        d = dict(src_dict)
        month_no = d.pop("month_no")

        def _parse_built_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                built_at_type_0 = datetime.datetime.fromisoformat(data)

                return built_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        built_at = _parse_built_at(d.pop("built_at"))

        rows = []
        _rows = d.pop("rows")
        for rows_item_data in _rows:
            rows_item = SeoDeskClientDetailLatestRanksType0RowsItem.from_dict(rows_item_data)

            rows.append(rows_item)

        seo_desk_client_detail_latest_ranks_type_0 = cls(
            month_no=month_no,
            built_at=built_at,
            rows=rows,
        )

        seo_desk_client_detail_latest_ranks_type_0.additional_properties = d
        return seo_desk_client_detail_latest_ranks_type_0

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
