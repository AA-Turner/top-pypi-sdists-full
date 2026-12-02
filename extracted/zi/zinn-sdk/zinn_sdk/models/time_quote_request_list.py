from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.time_quote_request import TimeQuoteRequest


T = TypeVar("T", bound="TimeQuoteRequestList")


@_attrs_define
class TimeQuoteRequestList:
    """
    Attributes:
        data (list[TimeQuoteRequest]):
        total (int): The TRUE number of open requests; `data` is capped at 200, oldest first.
    """

    data: list[TimeQuoteRequest]
    total: int

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "total": total,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.time_quote_request import TimeQuoteRequest  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = TimeQuoteRequest.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        time_quote_request_list = cls(
            data=data,
            total=total,
        )

        return time_quote_request_list
