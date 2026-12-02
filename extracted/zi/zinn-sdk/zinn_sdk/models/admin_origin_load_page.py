from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.admin_origin_load_row import AdminOriginLoadRow


T = TypeVar("T", bound="AdminOriginLoadPage")


@_attrs_define
class AdminOriginLoadPage:
    """
    Attributes:
        data (list[AdminOriginLoadRow]):
        total (int):
        slow_total (int):
        watching_total (int):
        checked_at (datetime.datetime | None):
        blind (bool):
        limit (int):
        offset (int):
        measured (int | None | Unset): Sites with traffic in the last check; -1 = the logs could not be read.
    """

    data: list[AdminOriginLoadRow]
    total: int
    slow_total: int
    watching_total: int
    checked_at: datetime.datetime | None
    blind: bool
    limit: int
    offset: int
    measured: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        slow_total = self.slow_total

        watching_total = self.watching_total

        checked_at: None | str
        if isinstance(self.checked_at, datetime.datetime):
            checked_at = self.checked_at.isoformat()
        else:
            checked_at = self.checked_at

        blind = self.blind

        limit = self.limit

        offset = self.offset

        measured: int | None | Unset
        if isinstance(self.measured, Unset):
            measured = UNSET
        else:
            measured = self.measured

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "slow_total": slow_total,
                "watching_total": watching_total,
                "checked_at": checked_at,
                "blind": blind,
                "limit": limit,
                "offset": offset,
            }
        )
        if measured is not UNSET:
            field_dict["measured"] = measured

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_origin_load_row import AdminOriginLoadRow  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminOriginLoadRow.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        slow_total = d.pop("slow_total")

        watching_total = d.pop("watching_total")

        def _parse_checked_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                checked_at_type_0 = datetime.datetime.fromisoformat(data)

                return checked_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        checked_at = _parse_checked_at(d.pop("checked_at"))

        blind = d.pop("blind")

        limit = d.pop("limit")

        offset = d.pop("offset")

        def _parse_measured(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        measured = _parse_measured(d.pop("measured", UNSET))

        admin_origin_load_page = cls(
            data=data,
            total=total,
            slow_total=slow_total,
            watching_total=watching_total,
            checked_at=checked_at,
            blind=blind,
            limit=limit,
            offset=offset,
            measured=measured,
        )

        admin_origin_load_page.additional_properties = d
        return admin_origin_load_page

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
