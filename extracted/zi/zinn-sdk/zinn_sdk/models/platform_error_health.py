from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="PlatformErrorHealth")


@_attrs_define
class PlatformErrorHealth:
    """Whether the list above can be believed. Three separate facts, because one boolean could not say which: a quiet
    estate and a dead handler both report zero rows, and only the heartbeat's age separates them.

        Attributes:
            recorded (int): Issues recorded
            heartbeat_seen (bool): False when the probe has never run — unproven, not healthy.
            stale (bool): The probe is late, so this list is NOT being updated. The console shows a warning instead of
                "nothing is wrong".
            heartbeat_at (datetime.datetime | None | Unset):
    """

    recorded: int
    heartbeat_seen: bool
    stale: bool
    heartbeat_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        recorded = self.recorded

        heartbeat_seen = self.heartbeat_seen

        stale = self.stale

        heartbeat_at: None | str | Unset
        if isinstance(self.heartbeat_at, Unset):
            heartbeat_at = UNSET
        elif isinstance(self.heartbeat_at, datetime.datetime):
            heartbeat_at = self.heartbeat_at.isoformat()
        else:
            heartbeat_at = self.heartbeat_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "recorded": recorded,
                "heartbeat_seen": heartbeat_seen,
                "stale": stale,
            }
        )
        if heartbeat_at is not UNSET:
            field_dict["heartbeat_at"] = heartbeat_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        recorded = d.pop("recorded")

        heartbeat_seen = d.pop("heartbeat_seen")

        stale = d.pop("stale")

        def _parse_heartbeat_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                heartbeat_at_type_0 = datetime.datetime.fromisoformat(data)

                return heartbeat_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        heartbeat_at = _parse_heartbeat_at(d.pop("heartbeat_at", UNSET))

        platform_error_health = cls(
            recorded=recorded,
            heartbeat_seen=heartbeat_seen,
            stale=stale,
            heartbeat_at=heartbeat_at,
        )

        platform_error_health.additional_properties = d
        return platform_error_health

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
