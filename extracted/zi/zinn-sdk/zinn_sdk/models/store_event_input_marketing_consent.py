from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="StoreEventInputMarketingConsent")


@_attrs_define
class StoreEventInputMarketingConsent:
    """The shopper's marketing tick, as the store captured it. A flow enrols only when `ticked` is true, `channel` is email
    and `captured_at` is at or before `occurred_at`.

        Attributes:
            ticked (bool | Unset):
            channel (str | Unset):
            captured_at (datetime.datetime | Unset):
            wording_version (str | Unset):
            wording (str | Unset): The words beside the box the shopper saw.
    """

    ticked: bool | Unset = UNSET
    channel: str | Unset = UNSET
    captured_at: datetime.datetime | Unset = UNSET
    wording_version: str | Unset = UNSET
    wording: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ticked = self.ticked

        channel = self.channel

        captured_at: str | Unset = UNSET
        if not isinstance(self.captured_at, Unset):
            captured_at = self.captured_at.isoformat()

        wording_version = self.wording_version

        wording = self.wording

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if ticked is not UNSET:
            field_dict["ticked"] = ticked
        if channel is not UNSET:
            field_dict["channel"] = channel
        if captured_at is not UNSET:
            field_dict["captured_at"] = captured_at
        if wording_version is not UNSET:
            field_dict["wording_version"] = wording_version
        if wording is not UNSET:
            field_dict["wording"] = wording

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ticked = d.pop("ticked", UNSET)

        channel = d.pop("channel", UNSET)

        _captured_at = d.pop("captured_at", UNSET)
        captured_at: datetime.datetime | Unset
        if isinstance(_captured_at, Unset):
            captured_at = UNSET
        else:
            captured_at = datetime.datetime.fromisoformat(_captured_at)

        wording_version = d.pop("wording_version", UNSET)

        wording = d.pop("wording", UNSET)

        store_event_input_marketing_consent = cls(
            ticked=ticked,
            channel=channel,
            captured_at=captured_at,
            wording_version=wording_version,
            wording=wording,
        )

        store_event_input_marketing_consent.additional_properties = d
        return store_event_input_marketing_consent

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
