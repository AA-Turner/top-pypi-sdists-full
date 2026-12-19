from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.partner_webhook import PartnerWebhook


T = TypeVar("T", bound="ResellerWebhookList")


@_attrs_define
class ResellerWebhookList:
    """
    Attributes:
        items (list[PartnerWebhook]):
        available_events (list[str]): Every event type you may subscribe to.
    """

    items: list[PartnerWebhook]
    available_events: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        available_events = self.available_events

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "available_events": available_events,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_webhook import PartnerWebhook  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = PartnerWebhook.from_dict(items_item_data)

            items.append(items_item)

        available_events = cast(list[str], d.pop("available_events"))

        reseller_webhook_list = cls(
            items=items,
            available_events=available_events,
        )

        reseller_webhook_list.additional_properties = d
        return reseller_webhook_list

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
