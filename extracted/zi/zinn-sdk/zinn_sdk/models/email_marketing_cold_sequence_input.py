from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="EmailMarketingColdSequenceInput")


@_attrs_define
class EmailMarketingColdSequenceInput:
    """
    Attributes:
        name (str | Unset):
        locale (str | Unset): The language of the footer the sender adds.
        time_zone (str | Unset): IANA zone the window is read in.
        window_days (list[int] | Unset): ISO weekdays, 1 = Monday.
        window_start_hour (int | Unset):
        window_end_hour (int | Unset):
        stop_on_company_reply (bool | Unset):
        track_opens (bool | Unset): Must be false for now.
        track_clicks (bool | Unset): Must be false for now.
        postal_address (str | Unset):
        mailbox_ids (list[UUID] | Unset):
    """

    name: str | Unset = UNSET
    locale: str | Unset = UNSET
    time_zone: str | Unset = UNSET
    window_days: list[int] | Unset = UNSET
    window_start_hour: int | Unset = UNSET
    window_end_hour: int | Unset = UNSET
    stop_on_company_reply: bool | Unset = UNSET
    track_opens: bool | Unset = UNSET
    track_clicks: bool | Unset = UNSET
    postal_address: str | Unset = UNSET
    mailbox_ids: list[UUID] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        locale = self.locale

        time_zone = self.time_zone

        window_days: list[int] | Unset = UNSET
        if not isinstance(self.window_days, Unset):
            window_days = self.window_days

        window_start_hour = self.window_start_hour

        window_end_hour = self.window_end_hour

        stop_on_company_reply = self.stop_on_company_reply

        track_opens = self.track_opens

        track_clicks = self.track_clicks

        postal_address = self.postal_address

        mailbox_ids: list[str] | Unset = UNSET
        if not isinstance(self.mailbox_ids, Unset):
            mailbox_ids = []
            for mailbox_ids_item_data in self.mailbox_ids:
                mailbox_ids_item = str(mailbox_ids_item_data)
                mailbox_ids.append(mailbox_ids_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if name is not UNSET:
            field_dict["name"] = name
        if locale is not UNSET:
            field_dict["locale"] = locale
        if time_zone is not UNSET:
            field_dict["time_zone"] = time_zone
        if window_days is not UNSET:
            field_dict["window_days"] = window_days
        if window_start_hour is not UNSET:
            field_dict["window_start_hour"] = window_start_hour
        if window_end_hour is not UNSET:
            field_dict["window_end_hour"] = window_end_hour
        if stop_on_company_reply is not UNSET:
            field_dict["stop_on_company_reply"] = stop_on_company_reply
        if track_opens is not UNSET:
            field_dict["track_opens"] = track_opens
        if track_clicks is not UNSET:
            field_dict["track_clicks"] = track_clicks
        if postal_address is not UNSET:
            field_dict["postal_address"] = postal_address
        if mailbox_ids is not UNSET:
            field_dict["mailbox_ids"] = mailbox_ids

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name", UNSET)

        locale = d.pop("locale", UNSET)

        time_zone = d.pop("time_zone", UNSET)

        window_days = cast(list[int], d.pop("window_days", UNSET))

        window_start_hour = d.pop("window_start_hour", UNSET)

        window_end_hour = d.pop("window_end_hour", UNSET)

        stop_on_company_reply = d.pop("stop_on_company_reply", UNSET)

        track_opens = d.pop("track_opens", UNSET)

        track_clicks = d.pop("track_clicks", UNSET)

        postal_address = d.pop("postal_address", UNSET)

        _mailbox_ids = d.pop("mailbox_ids", UNSET)
        mailbox_ids: list[UUID] | Unset = UNSET
        if _mailbox_ids is not UNSET:
            mailbox_ids = []
            for mailbox_ids_item_data in _mailbox_ids:
                mailbox_ids_item = UUID(mailbox_ids_item_data)

                mailbox_ids.append(mailbox_ids_item)

        email_marketing_cold_sequence_input = cls(
            name=name,
            locale=locale,
            time_zone=time_zone,
            window_days=window_days,
            window_start_hour=window_start_hour,
            window_end_hour=window_end_hour,
            stop_on_company_reply=stop_on_company_reply,
            track_opens=track_opens,
            track_clicks=track_clicks,
            postal_address=postal_address,
            mailbox_ids=mailbox_ids,
        )

        email_marketing_cold_sequence_input.additional_properties = d
        return email_marketing_cold_sequence_input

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
