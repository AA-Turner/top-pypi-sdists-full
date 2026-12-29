from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdMailboxUpdate")


@_attrs_define
class EmailMarketingColdMailboxUpdate:
    """
    Attributes:
        display_name (str | Unset):
        daily_cap (int | Unset):
        min_gap_seconds (int | Unset):
        paused (bool | Unset):
        password (str | Unset): The mailbox's new password or app password. Only for a mailbox whose `takes_password` is
            true. Saving it starts a new check.
        send_ramp (bool | Unset): The new-box send ramp: prospect mail climbs 10, 20, 30 a day over the box's first two
            weeks (never above daily_cap) instead of opening at the full cap. On for every box connected from 2026-12-20;
            false sends the full daily_cap from today.
    """

    display_name: str | Unset = UNSET
    daily_cap: int | Unset = UNSET
    min_gap_seconds: int | Unset = UNSET
    paused: bool | Unset = UNSET
    password: str | Unset = UNSET
    send_ramp: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        display_name = self.display_name

        daily_cap = self.daily_cap

        min_gap_seconds = self.min_gap_seconds

        paused = self.paused

        password = self.password

        send_ramp = self.send_ramp

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if display_name is not UNSET:
            field_dict["display_name"] = display_name
        if daily_cap is not UNSET:
            field_dict["daily_cap"] = daily_cap
        if min_gap_seconds is not UNSET:
            field_dict["min_gap_seconds"] = min_gap_seconds
        if paused is not UNSET:
            field_dict["paused"] = paused
        if password is not UNSET:
            field_dict["password"] = password
        if send_ramp is not UNSET:
            field_dict["send_ramp"] = send_ramp

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        display_name = d.pop("display_name", UNSET)

        daily_cap = d.pop("daily_cap", UNSET)

        min_gap_seconds = d.pop("min_gap_seconds", UNSET)

        paused = d.pop("paused", UNSET)

        password = d.pop("password", UNSET)

        send_ramp = d.pop("send_ramp", UNSET)

        email_marketing_cold_mailbox_update = cls(
            display_name=display_name,
            daily_cap=daily_cap,
            min_gap_seconds=min_gap_seconds,
            paused=paused,
            password=password,
            send_ramp=send_ramp,
        )

        email_marketing_cold_mailbox_update.additional_properties = d
        return email_marketing_cold_mailbox_update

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
