from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="AdsServerEventsReceived")


@_attrs_define
class AdsServerEventsReceived:
    """
    Attributes:
        created (int):
        duplicates (int): Events whose `event_id` was already stored (or repeated in this request).
        duplicate_event_ids (list[str]): The first 50 duplicate ids.
        fan_out_started (bool): False only when nothing was new, or the background fan-out could not start (it then runs
            with the daily step).
    """

    created: int
    duplicates: int
    duplicate_event_ids: list[str]
    fan_out_started: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created = self.created

        duplicates = self.duplicates

        duplicate_event_ids = self.duplicate_event_ids

        fan_out_started = self.fan_out_started

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created": created,
                "duplicates": duplicates,
                "duplicate_event_ids": duplicate_event_ids,
                "fan_out_started": fan_out_started,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        created = d.pop("created")

        duplicates = d.pop("duplicates")

        duplicate_event_ids = cast(list[str], d.pop("duplicate_event_ids"))

        fan_out_started = d.pop("fan_out_started")

        ads_server_events_received = cls(
            created=created,
            duplicates=duplicates,
            duplicate_event_ids=duplicate_event_ids,
            fan_out_started=fan_out_started,
        )

        ads_server_events_received.additional_properties = d
        return ads_server_events_received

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
