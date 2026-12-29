from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.container_live_reason import ContainerLiveReason

T = TypeVar("T", bound="ContainerLive")


@_attrs_define
class ContainerLive:
    """
    Attributes:
        available (bool):
        reason (ContainerLiveReason):
        enabled (bool):
        stopped (bool): Stopped by us; contact support.
        script_tag (str): The one line to add to the app's pages.
        client_url (str):
        counted (bool): False when the numbers could not be read just now.
        pages (int): Pages open now.
        pages_limit (int):
        sent_month (int):
        delivered_month (int): One message on ten open pages counts as ten.
        delivered_month_limit (int):
        paused (bool): The month's updates are used; nothing is charged.
    """

    available: bool
    reason: ContainerLiveReason
    enabled: bool
    stopped: bool
    script_tag: str
    client_url: str
    counted: bool
    pages: int
    pages_limit: int
    sent_month: int
    delivered_month: int
    delivered_month_limit: int
    paused: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        available = self.available

        reason = self.reason.value

        enabled = self.enabled

        stopped = self.stopped

        script_tag = self.script_tag

        client_url = self.client_url

        counted = self.counted

        pages = self.pages

        pages_limit = self.pages_limit

        sent_month = self.sent_month

        delivered_month = self.delivered_month

        delivered_month_limit = self.delivered_month_limit

        paused = self.paused

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "available": available,
                "reason": reason,
                "enabled": enabled,
                "stopped": stopped,
                "script_tag": script_tag,
                "client_url": client_url,
                "counted": counted,
                "pages": pages,
                "pages_limit": pages_limit,
                "sent_month": sent_month,
                "delivered_month": delivered_month,
                "delivered_month_limit": delivered_month_limit,
                "paused": paused,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        available = d.pop("available")

        reason = ContainerLiveReason(d.pop("reason"))

        enabled = d.pop("enabled")

        stopped = d.pop("stopped")

        script_tag = d.pop("script_tag")

        client_url = d.pop("client_url")

        counted = d.pop("counted")

        pages = d.pop("pages")

        pages_limit = d.pop("pages_limit")

        sent_month = d.pop("sent_month")

        delivered_month = d.pop("delivered_month")

        delivered_month_limit = d.pop("delivered_month_limit")

        paused = d.pop("paused")

        container_live = cls(
            available=available,
            reason=reason,
            enabled=enabled,
            stopped=stopped,
            script_tag=script_tag,
            client_url=client_url,
            counted=counted,
            pages=pages,
            pages_limit=pages_limit,
            sent_month=sent_month,
            delivered_month=delivered_month,
            delivered_month_limit=delivered_month_limit,
            paused=paused,
        )

        container_live.additional_properties = d
        return container_live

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
