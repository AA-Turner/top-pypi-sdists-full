from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.live_stream_state import LiveStreamState
from ..types import UNSET, Unset

T = TypeVar("T", bound="LiveStream")


@_attrs_define
class LiveStream:
    """⛔⛔ There is **no push-URL field here and there must never be one.** The RTMP/SRT push URL embeds a stream key:
    whoever holds it can broadcast as the customer.

        Attributes:
            id (str):
            name (str):
            state (LiveStreamState): `idle` = the channel is enabled and nothing is arriving; `ready` = bytes are arriving
                now. ⛔ Not the same question, and rendering the first as the second sends a customer to publish a player at an
                empty manifest.
            playback_url (str | Unset): HLS manifest a player points at. Public; safe to render.
            poster_url (str | Unset):
            recording (bool | Unset): Whether the provider is also recording this broadcast to stored video.
            created_at (datetime.datetime | None | Unset):
    """

    id: str
    name: str
    state: LiveStreamState
    playback_url: str | Unset = UNSET
    poster_url: str | Unset = UNSET
    recording: bool | Unset = UNSET
    created_at: datetime.datetime | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        name = self.name

        state = self.state.value

        playback_url = self.playback_url

        poster_url = self.poster_url

        recording = self.recording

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
        if playback_url is not UNSET:
            field_dict["playback_url"] = playback_url
        if poster_url is not UNSET:
            field_dict["poster_url"] = poster_url
        if recording is not UNSET:
            field_dict["recording"] = recording
        if created_at is not UNSET:
            field_dict["created_at"] = created_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = d.pop("id")

        name = d.pop("name")

        state = LiveStreamState(d.pop("state"))

        playback_url = d.pop("playback_url", UNSET)

        poster_url = d.pop("poster_url", UNSET)

        recording = d.pop("recording", UNSET)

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

        live_stream = cls(
            id=id,
            name=name,
            state=state,
            playback_url=playback_url,
            poster_url=poster_url,
            recording=recording,
            created_at=created_at,
        )

        live_stream.additional_properties = d
        return live_stream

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
