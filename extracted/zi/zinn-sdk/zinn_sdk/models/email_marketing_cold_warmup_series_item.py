from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingColdWarmupSeriesItem")


@_attrs_define
class EmailMarketingColdWarmupSeriesItem:
    """
    Attributes:
        day (datetime.date):
        target (int):
        sent (int):
        opened (int):
        rescued (int):
        replied (int):
    """

    day: datetime.date
    target: int
    sent: int
    opened: int
    rescued: int
    replied: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        day = self.day.isoformat()

        target = self.target

        sent = self.sent

        opened = self.opened

        rescued = self.rescued

        replied = self.replied

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "day": day,
                "target": target,
                "sent": sent,
                "opened": opened,
                "rescued": rescued,
                "replied": replied,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        day = datetime.date.fromisoformat(d.pop("day"))

        target = d.pop("target")

        sent = d.pop("sent")

        opened = d.pop("opened")

        rescued = d.pop("rescued")

        replied = d.pop("replied")

        email_marketing_cold_warmup_series_item = cls(
            day=day,
            target=target,
            sent=sent,
            opened=opened,
            rescued=rescued,
            replied=replied,
        )

        email_marketing_cold_warmup_series_item.additional_properties = d
        return email_marketing_cold_warmup_series_item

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
