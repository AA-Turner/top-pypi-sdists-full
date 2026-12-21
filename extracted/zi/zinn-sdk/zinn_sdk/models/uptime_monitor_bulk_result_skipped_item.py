from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.uptime_monitor_bulk_result_skipped_item_reason import UptimeMonitorBulkResultSkippedItemReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="UptimeMonitorBulkResultSkippedItem")


@_attrs_define
class UptimeMonitorBulkResultSkippedItem:
    """
    Attributes:
        url (str): The line as pasted.
        reason (UptimeMonitorBulkResultSkippedItemReason): `duplicate`: already watched, or twice in this paste.
            `invalid`: not a public web address (`message` says why).
        message (None | str | Unset):
    """

    url: str
    reason: UptimeMonitorBulkResultSkippedItemReason
    message: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        url = self.url

        reason = self.reason.value

        message: None | str | Unset
        if isinstance(self.message, Unset):
            message = UNSET
        else:
            message = self.message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "url": url,
                "reason": reason,
            }
        )
        if message is not UNSET:
            field_dict["message"] = message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        url = d.pop("url")

        reason = UptimeMonitorBulkResultSkippedItemReason(d.pop("reason"))

        def _parse_message(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        message = _parse_message(d.pop("message", UNSET))

        uptime_monitor_bulk_result_skipped_item = cls(
            url=url,
            reason=reason,
            message=message,
        )

        uptime_monitor_bulk_result_skipped_item.additional_properties = d
        return uptime_monitor_bulk_result_skipped_item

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
