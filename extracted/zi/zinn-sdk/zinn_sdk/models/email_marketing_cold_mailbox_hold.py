from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdMailboxHold")


@_attrs_define
class EmailMarketingColdMailboxHold:
    """CB-A2: a staff hold. When `staff` is true the box is paused by our team and the customer cannot resume it
    (`refusal.campaigns.coldStaffHold`, 409); staff lift it by resolving the box's abuse case with `reinstate: true`.
    CB-A3: `auto_until` is set while a bounce auto-pause runs (over 5% hard bounces of 20+ sends in 24 h, customer boxes
    only); the customer cannot resume before it (`refusal.campaigns.coldAutoPausedBounces`, 409) and the box restarts
    itself then.

        Attributes:
            staff (bool):
            reason (str): The staff hold reason code, empty when no staff hold is set.
            auto_until (datetime.datetime | None | Unset): When the CB-A3 bounce auto-pause ends; null when none is running.
    """

    staff: bool
    reason: str
    auto_until: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        staff = self.staff

        reason = self.reason

        auto_until: None | str | Unset
        if isinstance(self.auto_until, Unset):
            auto_until = UNSET
        elif isinstance(self.auto_until, datetime.datetime):
            auto_until = self.auto_until.isoformat()
        else:
            auto_until = self.auto_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "staff": staff,
                "reason": reason,
            }
        )
        if auto_until is not UNSET:
            field_dict["auto_until"] = auto_until

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        staff = d.pop("staff")

        reason = d.pop("reason")

        def _parse_auto_until(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                auto_until_type_0 = datetime.datetime.fromisoformat(data)

                return auto_until_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        auto_until = _parse_auto_until(d.pop("auto_until", UNSET))

        email_marketing_cold_mailbox_hold = cls(
            staff=staff,
            reason=reason,
            auto_until=auto_until,
        )

        email_marketing_cold_mailbox_hold.additional_properties = d
        return email_marketing_cold_mailbox_hold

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
