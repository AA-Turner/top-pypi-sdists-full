from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.admin_pbn_boost_list_data_item import AdminPbnBoostListDataItem
    from ..models.admin_pbn_boost_list_waiting_by_server_item import AdminPbnBoostListWaitingByServerItem


T = TypeVar("T", bound="AdminPbnBoostList")


@_attrs_define
class AdminPbnBoostList:
    """
    Attributes:
        data (list[AdminPbnBoostListDataItem]):
        waiting_by_server (list[AdminPbnBoostListWaitingByServerItem]):
    """

    data: list[AdminPbnBoostListDataItem]
    waiting_by_server: list[AdminPbnBoostListWaitingByServerItem]

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        waiting_by_server = []
        for waiting_by_server_item_data in self.waiting_by_server:
            waiting_by_server_item = waiting_by_server_item_data.to_dict()
            waiting_by_server.append(waiting_by_server_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "data": data,
                "waiting_by_server": waiting_by_server,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_pbn_boost_list_data_item import AdminPbnBoostListDataItem  # noqa: PLC0415
        from ..models.admin_pbn_boost_list_waiting_by_server_item import AdminPbnBoostListWaitingByServerItem  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminPbnBoostListDataItem.from_dict(data_item_data)

            data.append(data_item)

        waiting_by_server = []
        _waiting_by_server = d.pop("waiting_by_server")
        for waiting_by_server_item_data in _waiting_by_server:
            waiting_by_server_item = AdminPbnBoostListWaitingByServerItem.from_dict(waiting_by_server_item_data)

            waiting_by_server.append(waiting_by_server_item)

        admin_pbn_boost_list = cls(
            data=data,
            waiting_by_server=waiting_by_server,
        )

        return admin_pbn_boost_list
