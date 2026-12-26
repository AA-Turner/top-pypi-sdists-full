from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="ScheduleEmailMarketingCampaignBody")


@_attrs_define
class ScheduleEmailMarketingCampaignBody:
    """
    Attributes:
        send_at (str): Wall-clock date and time, YYYY-MM-DDTHH:MM, in time_zone.
        time_zone (str): IANA time zone name, for example Europe/London.
    """

    send_at: str
    time_zone: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        send_at = self.send_at

        time_zone = self.time_zone

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "send_at": send_at,
                "time_zone": time_zone,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        send_at = d.pop("send_at")

        time_zone = d.pop("time_zone")

        schedule_email_marketing_campaign_body = cls(
            send_at=send_at,
            time_zone=time_zone,
        )

        schedule_email_marketing_campaign_body.additional_properties = d
        return schedule_email_marketing_campaign_body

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
