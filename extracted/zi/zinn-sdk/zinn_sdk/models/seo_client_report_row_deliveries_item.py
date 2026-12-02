from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.seo_client_report_row_deliveries_item_channel import SeoClientReportRowDeliveriesItemChannel
from ..types import UNSET, Unset

T = TypeVar("T", bound="SeoClientReportRowDeliveriesItem")


@_attrs_define
class SeoClientReportRowDeliveriesItem:
    """
    Attributes:
        channel (SeoClientReportRowDeliveriesItemChannel | Unset):
        delivered_at (datetime.datetime | Unset):
        delivered_by (str | Unset):
    """

    channel: SeoClientReportRowDeliveriesItemChannel | Unset = UNSET
    delivered_at: datetime.datetime | Unset = UNSET
    delivered_by: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        channel: str | Unset = UNSET
        if not isinstance(self.channel, Unset):
            channel = self.channel.value

        delivered_at: str | Unset = UNSET
        if not isinstance(self.delivered_at, Unset):
            delivered_at = self.delivered_at.isoformat()

        delivered_by = self.delivered_by

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if channel is not UNSET:
            field_dict["channel"] = channel
        if delivered_at is not UNSET:
            field_dict["delivered_at"] = delivered_at
        if delivered_by is not UNSET:
            field_dict["delivered_by"] = delivered_by

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _channel = d.pop("channel", UNSET)
        channel: SeoClientReportRowDeliveriesItemChannel | Unset
        if isinstance(_channel, Unset):
            channel = UNSET
        else:
            channel = SeoClientReportRowDeliveriesItemChannel(_channel)

        _delivered_at = d.pop("delivered_at", UNSET)
        delivered_at: datetime.datetime | Unset
        if isinstance(_delivered_at, Unset):
            delivered_at = UNSET
        else:
            delivered_at = datetime.datetime.fromisoformat(_delivered_at)

        delivered_by = d.pop("delivered_by", UNSET)

        seo_client_report_row_deliveries_item = cls(
            channel=channel,
            delivered_at=delivered_at,
            delivered_by=delivered_by,
        )

        seo_client_report_row_deliveries_item.additional_properties = d
        return seo_client_report_row_deliveries_item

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
