from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="EmailMarketingColdMailboxSendRamp")


@_attrs_define
class EmailMarketingColdMailboxSendRamp:
    """The new-box send ramp. today_limit is today's prospect limit (daily_cap once the ramp is over or off); full_on is
    the UTC day the box reaches daily_cap, null when it already has or the ramp is off.

        Attributes:
            enabled (bool):
            today_limit (int):
            full_on (datetime.date | None):
    """

    enabled: bool
    today_limit: int
    full_on: datetime.date | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        enabled = self.enabled

        today_limit = self.today_limit

        full_on: None | str
        if isinstance(self.full_on, datetime.date):
            full_on = self.full_on.isoformat()
        else:
            full_on = self.full_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "enabled": enabled,
                "today_limit": today_limit,
                "full_on": full_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        enabled = d.pop("enabled")

        today_limit = d.pop("today_limit")

        def _parse_full_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                full_on_type_0 = datetime.date.fromisoformat(data)

                return full_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        full_on = _parse_full_on(d.pop("full_on"))

        email_marketing_cold_mailbox_send_ramp = cls(
            enabled=enabled,
            today_limit=today_limit,
            full_on=full_on,
        )

        email_marketing_cold_mailbox_send_ramp.additional_properties = d
        return email_marketing_cold_mailbox_send_ramp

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
