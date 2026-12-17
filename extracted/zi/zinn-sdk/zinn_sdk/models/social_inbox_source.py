from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SocialInboxSource")


@_attrs_define
class SocialInboxSource:
    """
    Attributes:
        connection_id (UUID):
        channel (str):
        label (str):
        covered (bool): Whether this network's inbox is read here.
        reviews (bool): Whether this network's inbox is its reviews (Google Business Profile, Facebook Page; row 25).
        byo (bool): Whether the connection uses the customer's own developer app.
        fetched_at (datetime.datetime | None):
        error (None | str): Why the last read failed: reviews_not_approved = the network has not granted the app the
            review permission yet (connect your own app to read reviews now), needs_reconnect, rate_limited, unavailable,
            not_covered.
    """

    connection_id: UUID
    channel: str
    label: str
    covered: bool
    reviews: bool
    byo: bool
    fetched_at: datetime.datetime | None
    error: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        connection_id = str(self.connection_id)

        channel = self.channel

        label = self.label

        covered = self.covered

        reviews = self.reviews

        byo = self.byo

        fetched_at: None | str
        if isinstance(self.fetched_at, datetime.datetime):
            fetched_at = self.fetched_at.isoformat()
        else:
            fetched_at = self.fetched_at

        error: None | str
        error = self.error

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "connection_id": connection_id,
                "channel": channel,
                "label": label,
                "covered": covered,
                "reviews": reviews,
                "byo": byo,
                "fetched_at": fetched_at,
                "error": error,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        connection_id = UUID(d.pop("connection_id"))

        channel = d.pop("channel")

        label = d.pop("label")

        covered = d.pop("covered")

        reviews = d.pop("reviews")

        byo = d.pop("byo")

        def _parse_fetched_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                fetched_at_type_0 = datetime.datetime.fromisoformat(data)

                return fetched_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        fetched_at = _parse_fetched_at(d.pop("fetched_at"))

        def _parse_error(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        error = _parse_error(d.pop("error"))

        social_inbox_source = cls(
            connection_id=connection_id,
            channel=channel,
            label=label,
            covered=covered,
            reviews=reviews,
            byo=byo,
            fetched_at=fetched_at,
            error=error,
        )

        social_inbox_source.additional_properties = d
        return social_inbox_source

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
