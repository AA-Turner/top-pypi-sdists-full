from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.serp_history_page_read_type_1 import SerpHistoryPageReadType1


T = TypeVar("T", bound="SerpHistoryPage")


@_attrs_define
class SerpHistoryPage:
    """A tracked keyword's search-result history (ANS-121).

    Attributes:
        key (str):
        price_micros (int): What a new read costs in Zinn® credit, USD micros.
        held_this_month (bool):
        charged (bool): True only on the request that bought this read.
        read (None | SerpHistoryPageReadType1):
    """

    key: str
    price_micros: int
    held_this_month: bool
    charged: bool
    read: None | SerpHistoryPageReadType1
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.serp_history_page_read_type_1 import SerpHistoryPageReadType1  # noqa: PLC0415

        key = self.key

        price_micros = self.price_micros

        held_this_month = self.held_this_month

        charged = self.charged

        read: dict[str, Any] | None
        if isinstance(self.read, SerpHistoryPageReadType1):
            read = self.read.to_dict()
        else:
            read = self.read

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "key": key,
                "price_micros": price_micros,
                "held_this_month": held_this_month,
                "charged": charged,
                "read": read,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.serp_history_page_read_type_1 import SerpHistoryPageReadType1  # noqa: PLC0415

        d = dict(src_dict)
        key = d.pop("key")

        price_micros = d.pop("price_micros")

        held_this_month = d.pop("held_this_month")

        charged = d.pop("charged")

        def _parse_read(data: object) -> None | SerpHistoryPageReadType1:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                read_type_1 = SerpHistoryPageReadType1.from_dict(data)

                return read_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SerpHistoryPageReadType1, data)

        read = _parse_read(d.pop("read"))

        serp_history_page = cls(
            key=key,
            price_micros=price_micros,
            held_this_month=held_this_month,
            charged=charged,
            read=read,
        )

        serp_history_page.additional_properties = d
        return serp_history_page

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
