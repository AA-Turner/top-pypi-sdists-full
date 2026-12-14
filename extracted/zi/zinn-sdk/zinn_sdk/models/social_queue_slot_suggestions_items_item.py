from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialQueueSlotSuggestionsItemsItem")


@_attrs_define
class SocialQueueSlotSuggestionsItemsItem:
    """
    Attributes:
        weekday (int): 0 is Monday.
        time (str): HH:MM in the requested time zone.
        already_added (bool):
    """

    weekday: int
    time: str
    already_added: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        weekday = self.weekday

        time = self.time

        already_added = self.already_added

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "weekday": weekday,
                "time": time,
                "already_added": already_added,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        weekday = d.pop("weekday")

        time = d.pop("time")

        already_added = d.pop("already_added")

        social_queue_slot_suggestions_items_item = cls(
            weekday=weekday,
            time=time,
            already_added=already_added,
        )

        social_queue_slot_suggestions_items_item.additional_properties = d
        return social_queue_slot_suggestions_items_item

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
