from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.launch_placement_channel import LaunchPlacementChannel
from ..models.launch_placement_state import LaunchPlacementState

T = TypeVar("T", bound="LaunchPlacement")


@_attrs_define
class LaunchPlacement:
    """
    Attributes:
        id (UUID):
        channel (LaunchPlacementChannel):
        site_domain (str):
        state (LaunchPlacementState):
        expected_on (datetime.date | None):
        launch_date (datetime.date | None):
        listing_url (str):
        reason_code (str):
    """

    id: UUID
    channel: LaunchPlacementChannel
    site_domain: str
    state: LaunchPlacementState
    expected_on: datetime.date | None
    launch_date: datetime.date | None
    listing_url: str
    reason_code: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        channel = self.channel.value

        site_domain = self.site_domain

        state = self.state.value

        expected_on: None | str
        if isinstance(self.expected_on, datetime.date):
            expected_on = self.expected_on.isoformat()
        else:
            expected_on = self.expected_on

        launch_date: None | str
        if isinstance(self.launch_date, datetime.date):
            launch_date = self.launch_date.isoformat()
        else:
            launch_date = self.launch_date

        listing_url = self.listing_url

        reason_code = self.reason_code

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "channel": channel,
                "site_domain": site_domain,
                "state": state,
                "expected_on": expected_on,
                "launch_date": launch_date,
                "listing_url": listing_url,
                "reason_code": reason_code,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        channel = LaunchPlacementChannel(d.pop("channel"))

        site_domain = d.pop("site_domain")

        state = LaunchPlacementState(d.pop("state"))

        def _parse_expected_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                expected_on_type_0 = datetime.date.fromisoformat(data)

                return expected_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        expected_on = _parse_expected_on(d.pop("expected_on"))

        def _parse_launch_date(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                launch_date_type_0 = datetime.date.fromisoformat(data)

                return launch_date_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        launch_date = _parse_launch_date(d.pop("launch_date"))

        listing_url = d.pop("listing_url")

        reason_code = d.pop("reason_code")

        launch_placement = cls(
            id=id,
            channel=channel,
            site_domain=site_domain,
            state=state,
            expected_on=expected_on,
            launch_date=launch_date,
            listing_url=listing_url,
            reason_code=reason_code,
        )

        launch_placement.additional_properties = d
        return launch_placement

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
