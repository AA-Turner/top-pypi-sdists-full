from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="DnsSyncResult")


@_attrs_define
class DnsSyncResult:
    """
    Attributes:
        synced (bool):
        record_count (int): The number of records visible to this product line at sync time (on the PBN line the hidden
            platform IP records are excluded — register #93).
        event_emitted (bool): Whether the domain.dns_changed propagation event was published.
    """

    synced: bool
    record_count: int
    event_emitted: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        synced = self.synced

        record_count = self.record_count

        event_emitted = self.event_emitted

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "synced": synced,
                "record_count": record_count,
                "event_emitted": event_emitted,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        synced = d.pop("synced")

        record_count = d.pop("record_count")

        event_emitted = d.pop("event_emitted")

        dns_sync_result = cls(
            synced=synced,
            record_count=record_count,
            event_emitted=event_emitted,
        )

        dns_sync_result.additional_properties = d
        return dns_sync_result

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
