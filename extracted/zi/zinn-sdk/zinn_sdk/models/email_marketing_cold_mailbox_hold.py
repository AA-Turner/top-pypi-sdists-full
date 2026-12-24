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
            cold_spam_stop (datetime.datetime | None | Unset): CB-A5: when the box's cold mail stopped because over 30% of
                20+ warm-up emails read back landed in spam; warm-up keeps going and cold mail resumes by itself under 15%. Null
                while cold mail is allowed.
            domain_pause (str | Unset): CB-A6: the refusal key saying why the box's domain paused it,
                `refusal.campaigns.coldPausedBlocklist` (domain on a blocklist) or `refusal.campaigns.coldPausedVendor` (mailbox
                vendor reports the domain warning, failed or not paid); empty otherwise. The customer cannot resume it (409 with
                that key); the box restarts by itself once the domain is healthy.
    """

    staff: bool
    reason: str
    auto_until: datetime.datetime | None | Unset = UNSET
    cold_spam_stop: datetime.datetime | None | Unset = UNSET
    domain_pause: str | Unset = UNSET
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

        cold_spam_stop: None | str | Unset
        if isinstance(self.cold_spam_stop, Unset):
            cold_spam_stop = UNSET
        elif isinstance(self.cold_spam_stop, datetime.datetime):
            cold_spam_stop = self.cold_spam_stop.isoformat()
        else:
            cold_spam_stop = self.cold_spam_stop

        domain_pause = self.domain_pause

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
        if cold_spam_stop is not UNSET:
            field_dict["cold_spam_stop"] = cold_spam_stop
        if domain_pause is not UNSET:
            field_dict["domain_pause"] = domain_pause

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

        def _parse_cold_spam_stop(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                cold_spam_stop_type_0 = datetime.datetime.fromisoformat(data)

                return cold_spam_stop_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        cold_spam_stop = _parse_cold_spam_stop(d.pop("cold_spam_stop", UNSET))

        domain_pause = d.pop("domain_pause", UNSET)

        email_marketing_cold_mailbox_hold = cls(
            staff=staff,
            reason=reason,
            auto_until=auto_until,
            cold_spam_stop=cold_spam_stop,
            domain_pause=domain_pause,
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
