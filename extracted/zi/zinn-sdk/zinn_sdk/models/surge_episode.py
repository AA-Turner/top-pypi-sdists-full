from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.surge_episode_offer import SurgeEpisodeOffer
from ..models.surge_episode_outcome import SurgeEpisodeOutcome

T = TypeVar("T", bound="SurgeEpisode")


@_attrs_define
class SurgeEpisode:
    """One measured surge and what was done about it (P7-260).

    Attributes:
        episode_id (UUID):
        outcome (SurgeEpisodeOutcome):
        reason (str): Why it was not boosted (off, capped, no_credit, box_full), or empty.
        level (int):
        price_usd_cents (int):
        started_at (datetime.datetime):
        ends_at (datetime.datetime | None):
        requests (int):
        slow (int):
        ep_faults (int):
        window_minutes (int):
        offer (SurgeEpisodeOffer): The one offer that fits this surge; empty when it was boosted.
        also_event_mode (bool): The surges repeat, so event mode is worth a look too.
    """

    episode_id: UUID
    outcome: SurgeEpisodeOutcome
    reason: str
    level: int
    price_usd_cents: int
    started_at: datetime.datetime
    ends_at: datetime.datetime | None
    requests: int
    slow: int
    ep_faults: int
    window_minutes: int
    offer: SurgeEpisodeOffer
    also_event_mode: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        episode_id = str(self.episode_id)

        outcome = self.outcome.value

        reason = self.reason

        level = self.level

        price_usd_cents = self.price_usd_cents

        started_at = self.started_at.isoformat()

        ends_at: None | str
        if isinstance(self.ends_at, datetime.datetime):
            ends_at = self.ends_at.isoformat()
        else:
            ends_at = self.ends_at

        requests = self.requests

        slow = self.slow

        ep_faults = self.ep_faults

        window_minutes = self.window_minutes

        offer = self.offer.value

        also_event_mode = self.also_event_mode

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "episode_id": episode_id,
                "outcome": outcome,
                "reason": reason,
                "level": level,
                "price_usd_cents": price_usd_cents,
                "started_at": started_at,
                "ends_at": ends_at,
                "requests": requests,
                "slow": slow,
                "ep_faults": ep_faults,
                "window_minutes": window_minutes,
                "offer": offer,
                "also_event_mode": also_event_mode,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        episode_id = UUID(d.pop("episode_id"))

        outcome = SurgeEpisodeOutcome(d.pop("outcome"))

        reason = d.pop("reason")

        level = d.pop("level")

        price_usd_cents = d.pop("price_usd_cents")

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        def _parse_ends_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                ends_at_type_0 = datetime.datetime.fromisoformat(data)

                return ends_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        ends_at = _parse_ends_at(d.pop("ends_at"))

        requests = d.pop("requests")

        slow = d.pop("slow")

        ep_faults = d.pop("ep_faults")

        window_minutes = d.pop("window_minutes")

        offer = SurgeEpisodeOffer(d.pop("offer"))

        also_event_mode = d.pop("also_event_mode")

        surge_episode = cls(
            episode_id=episode_id,
            outcome=outcome,
            reason=reason,
            level=level,
            price_usd_cents=price_usd_cents,
            started_at=started_at,
            ends_at=ends_at,
            requests=requests,
            slow=slow,
            ep_faults=ep_faults,
            window_minutes=window_minutes,
            offer=offer,
            also_event_mode=also_event_mode,
        )

        surge_episode.additional_properties = d
        return surge_episode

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
