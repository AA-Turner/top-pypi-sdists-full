from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_board import AdminBoard


T = TypeVar("T", bound="AdminBoardPage")


@_attrs_define
class AdminBoardPage:
    """
    Attributes:
        items (list[AdminBoard]):
        boards_total (int): Every board on the platform, counted before any filter is applied. This is what makes an
            empty `items` readable: a filter that matched nothing and a read that could see nothing render identically
            without it.
        filtered (int): How many boards matched the filter, which may exceed `page_size`.
        page_size (int):
        truncated (bool): Whether more boards matched than this page returned.
    """

    items: list[AdminBoard]
    boards_total: int
    filtered: int
    page_size: int
    truncated: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        boards_total = self.boards_total

        filtered = self.filtered

        page_size = self.page_size

        truncated = self.truncated

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "boards_total": boards_total,
                "filtered": filtered,
                "page_size": page_size,
                "truncated": truncated,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_board import AdminBoard  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = AdminBoard.from_dict(items_item_data)

            items.append(items_item)

        boards_total = d.pop("boards_total")

        filtered = d.pop("filtered")

        page_size = d.pop("page_size")

        truncated = d.pop("truncated")

        admin_board_page = cls(
            items=items,
            boards_total=boards_total,
            filtered=filtered,
            page_size=page_size,
            truncated=truncated,
        )

        admin_board_page.additional_properties = d
        return admin_board_page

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
