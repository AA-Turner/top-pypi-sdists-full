from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="ReceiveZinnHubLaunchEventBody")


@_attrs_define
class ReceiveZinnHubLaunchEventBody:
    """
    Attributes:
        event_id (str):
        request_ref (str):
        sequence (int):
        status (str): taken_over, not_mine, submitted, needs_changes, scheduled, live, refused, withdrawn, taken_down or
            expired.
        occurred_at (str | Unset):
        launch_date (None | str | Unset):
        listing_url (None | str | Unset):
        reason_code (None | str | Unset):
    """

    event_id: str
    request_ref: str
    sequence: int
    status: str
    occurred_at: str | Unset = UNSET
    launch_date: None | str | Unset = UNSET
    listing_url: None | str | Unset = UNSET
    reason_code: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event_id = self.event_id

        request_ref = self.request_ref

        sequence = self.sequence

        status = self.status

        occurred_at = self.occurred_at

        launch_date: None | str | Unset
        if isinstance(self.launch_date, Unset):
            launch_date = UNSET
        else:
            launch_date = self.launch_date

        listing_url: None | str | Unset
        if isinstance(self.listing_url, Unset):
            listing_url = UNSET
        else:
            listing_url = self.listing_url

        reason_code: None | str | Unset
        if isinstance(self.reason_code, Unset):
            reason_code = UNSET
        else:
            reason_code = self.reason_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "event_id": event_id,
                "request_ref": request_ref,
                "sequence": sequence,
                "status": status,
            }
        )
        if occurred_at is not UNSET:
            field_dict["occurred_at"] = occurred_at
        if launch_date is not UNSET:
            field_dict["launch_date"] = launch_date
        if listing_url is not UNSET:
            field_dict["listing_url"] = listing_url
        if reason_code is not UNSET:
            field_dict["reason_code"] = reason_code

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        event_id = d.pop("event_id")

        request_ref = d.pop("request_ref")

        sequence = d.pop("sequence")

        status = d.pop("status")

        occurred_at = d.pop("occurred_at", UNSET)

        def _parse_launch_date(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        launch_date = _parse_launch_date(d.pop("launch_date", UNSET))

        def _parse_listing_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        listing_url = _parse_listing_url(d.pop("listing_url", UNSET))

        def _parse_reason_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        reason_code = _parse_reason_code(d.pop("reason_code", UNSET))

        receive_zinn_hub_launch_event_body = cls(
            event_id=event_id,
            request_ref=request_ref,
            sequence=sequence,
            status=status,
            occurred_at=occurred_at,
            launch_date=launch_date,
            listing_url=listing_url,
            reason_code=reason_code,
        )

        receive_zinn_hub_launch_event_body.additional_properties = d
        return receive_zinn_hub_launch_event_body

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
