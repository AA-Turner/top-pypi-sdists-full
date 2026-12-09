from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define

if TYPE_CHECKING:
    from ..models.email_marketing_dedicated_ip_list_items_item import EmailMarketingDedicatedIpListItemsItem


T = TypeVar("T", bound="EmailMarketingDedicatedIpList")


@_attrs_define
class EmailMarketingDedicatedIpList:
    """
    Attributes:
        items (list[EmailMarketingDedicatedIpListItemsItem]):
    """

    items: list[EmailMarketingDedicatedIpListItemsItem]

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.email_marketing_dedicated_ip_list_items_item import EmailMarketingDedicatedIpListItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = EmailMarketingDedicatedIpListItemsItem.from_dict(items_item_data)

            items.append(items_item)

        email_marketing_dedicated_ip_list = cls(
            items=items,
        )

        return email_marketing_dedicated_ip_list
