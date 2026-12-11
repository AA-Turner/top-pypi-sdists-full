from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.zinn_hub_direct_publish_page_contract import ZinnHubDirectPublishPageContract

if TYPE_CHECKING:
    from ..models.zinn_hub_direct_publish_page_items_item import ZinnHubDirectPublishPageItemsItem


T = TypeVar("T", bound="ZinnHubDirectPublishPage")


@_attrs_define
class ZinnHubDirectPublishPage:
    """
    Attributes:
        contract (ZinnHubDirectPublishPageContract):
        next_cursor (None | str):
        items (list[ZinnHubDirectPublishPageItemsItem]):
    """

    contract: ZinnHubDirectPublishPageContract
    next_cursor: None | str
    items: list[ZinnHubDirectPublishPageItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        contract = self.contract.value

        next_cursor: None | str
        next_cursor = self.next_cursor

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "contract": contract,
                "next_cursor": next_cursor,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.zinn_hub_direct_publish_page_items_item import ZinnHubDirectPublishPageItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        contract = ZinnHubDirectPublishPageContract(d.pop("contract"))

        def _parse_next_cursor(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        next_cursor = _parse_next_cursor(d.pop("next_cursor"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = ZinnHubDirectPublishPageItemsItem.from_dict(items_item_data)

            items.append(items_item)

        zinn_hub_direct_publish_page = cls(
            contract=contract,
            next_cursor=next_cursor,
            items=items,
        )

        zinn_hub_direct_publish_page.additional_properties = d
        return zinn_hub_direct_publish_page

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
