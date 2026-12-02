from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.stored_video_state import StoredVideoState
from ..types import UNSET, Unset

T = TypeVar("T", bound="StoredVideo")


@_attrs_define
class StoredVideo:
    """
    Attributes:
        id (str):
        name (str):
        state (StoredVideoState):
        duration_seconds (int | None | Unset): ⛔ `null`, never `0`, while the provider has not measured it. Rendering a
            missing duration as `0:00` reads as a broken upload.
        size_bytes (int | None | Unset):
        playback_url (str | Unset):
        poster_url (str | Unset):
        created_at (datetime.datetime | None | Unset):
    """

    id: str
    name: str
    state: StoredVideoState
    duration_seconds: int | None | Unset = UNSET
    size_bytes: int | None | Unset = UNSET
    playback_url: str | Unset = UNSET
    poster_url: str | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        state = self.state.value

        duration_seconds: int | None | Unset
        if isinstance(self.duration_seconds, Unset):
            duration_seconds = UNSET
        else:
            duration_seconds = self.duration_seconds

        size_bytes: int | None | Unset
        if isinstance(self.size_bytes, Unset):
            size_bytes = UNSET
        else:
            size_bytes = self.size_bytes

        playback_url = self.playback_url

        poster_url = self.poster_url

        created_at: None | str | Unset
        if isinstance(self.created_at, Unset):
            created_at = UNSET
        elif isinstance(self.created_at, datetime.datetime):
            created_at = self.created_at.isoformat()
        else:
            created_at = self.created_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "state": state,
            }
        )
        if duration_seconds is not UNSET:
            field_dict["duration_seconds"] = duration_seconds
        if size_bytes is not UNSET:
            field_dict["size_bytes"] = size_bytes
        if playback_url is not UNSET:
            field_dict["playback_url"] = playback_url
        if poster_url is not UNSET:
            field_dict["poster_url"] = poster_url
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        state = StoredVideoState(d.pop("state"))

        def _parse_duration_seconds(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        duration_seconds = _parse_duration_seconds(d.pop("duration_seconds", UNSET))

        def _parse_size_bytes(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        size_bytes = _parse_size_bytes(d.pop("size_bytes", UNSET))

        playback_url = d.pop("playback_url", UNSET)

        poster_url = d.pop("poster_url", UNSET)

        def _parse_created_at(data: object) -> datetime.datetime | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                created_at_type_0 = datetime.datetime.fromisoformat(data)

                return created_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None | Unset, data)

        created_at = _parse_created_at(d.pop("created_at", UNSET))

        stored_video = cls(
            id=id,
            name=name,
            state=state,
            duration_seconds=duration_seconds,
            size_bytes=size_bytes,
            playback_url=playback_url,
            poster_url=poster_url,
            created_at=created_at,
        )

        stored_video.additional_properties = d
        return stored_video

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
