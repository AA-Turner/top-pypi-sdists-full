from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.social_queue_slot_suggestions_source import SocialQueueSlotSuggestionsSource

if TYPE_CHECKING:
    from ..models.social_queue_slot_suggestions_items_item import SocialQueueSlotSuggestionsItemsItem


T = TypeVar("T", bound="SocialQueueSlotSuggestions")


@_attrs_define
class SocialQueueSlotSuggestions:
    """
    Attributes:
        connection_id (UUID):
        channel (str):
        timezone (str):
        source (SocialQueueSlotSuggestionsSource): Where the times come from. network_default = the network's usual best
            times.
        items (list[SocialQueueSlotSuggestionsItemsItem]):
    """

    connection_id: UUID
    channel: str
    timezone: str
    source: SocialQueueSlotSuggestionsSource
    items: list[SocialQueueSlotSuggestionsItemsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        channel = self.channel

        timezone = self.timezone

        source = self.source.value

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "channel": channel,
                "timezone": timezone,
                "source": source,
                "items": items,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.social_queue_slot_suggestions_items_item import SocialQueueSlotSuggestionsItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        channel = d.pop("channel")

        timezone = d.pop("timezone")

        source = SocialQueueSlotSuggestionsSource(d.pop("source"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = SocialQueueSlotSuggestionsItemsItem.from_dict(items_item_data)

            items.append(items_item)

        social_queue_slot_suggestions = cls(
            connection_id=connection_id,
            channel=channel,
            timezone=timezone,
            source=source,
            items=items,
        )

        social_queue_slot_suggestions.additional_properties = d
        return social_queue_slot_suggestions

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
