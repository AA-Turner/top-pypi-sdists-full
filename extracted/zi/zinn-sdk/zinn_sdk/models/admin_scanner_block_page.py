from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_scanner_block import AdminScannerBlock
    from ..models.admin_scanner_block_switch import AdminScannerBlockSwitch


T = TypeVar("T", bound="AdminScannerBlockPage")


@_attrs_define
class AdminScannerBlockPage:
    """
    Attributes:
        data (list[AdminScannerBlock]):
        total (int):
        active (int):
        would_block_not_enforced (int):
        switch (AdminScannerBlockSwitch):
        limit (int):
        offset (int):
    """

    data: list[AdminScannerBlock]
    total: int
    active: int
    would_block_not_enforced: int
    switch: AdminScannerBlockSwitch
    limit: int
    offset: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        active = self.active

        would_block_not_enforced = self.would_block_not_enforced

        switch = self.switch.to_dict()

        limit = self.limit

        offset = self.offset

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "active": active,
                "would_block_not_enforced": would_block_not_enforced,
                "switch": switch,
                "limit": limit,
                "offset": offset,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_scanner_block import AdminScannerBlock  # noqa: PLC0415
        from ..models.admin_scanner_block_switch import AdminScannerBlockSwitch  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdminScannerBlock.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        active = d.pop("active")

        would_block_not_enforced = d.pop("would_block_not_enforced")

        switch = AdminScannerBlockSwitch.from_dict(d.pop("switch"))

        limit = d.pop("limit")

        offset = d.pop("offset")

        admin_scanner_block_page = cls(
            data=data,
            total=total,
            active=active,
            would_block_not_enforced=would_block_not_enforced,
            switch=switch,
            limit=limit,
            offset=offset,
        )

        admin_scanner_block_page.additional_properties = d
        return admin_scanner_block_page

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
