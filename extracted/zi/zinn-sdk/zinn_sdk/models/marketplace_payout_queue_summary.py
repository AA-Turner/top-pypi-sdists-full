from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="MarketplacePayoutQueueSummary")


@_attrs_define
class MarketplacePayoutQueueSummary:
    """⭐ What makes an empty `data` array readable (CLAUDE.md §2.44). A blind endpoint and an empty queue both return no
    rows; these counts are what tell them apart, and they keep the payouts the SELLER must fix separate from the ones an
    OPERATOR must send.

        Attributes:
            held_total (int): Every held payout, all reasons.
            awaiting_manual_send (int): The operator's own queue — what the payout alerts page about.
            held_unverified (int): Held for `unverified_vendor` or `no_destination` — the SELLER fixes these, so they are
                never summed into an operator's queue.
            oldest_manual_at (datetime.datetime | None): When the oldest hand-send payout was raised, or null when there are
                none. ⛔ null, never a zero timestamp: "none waiting" and "waiting since the epoch" must not be the same value.
            oldest_manual_age_hours (float): Age of the oldest hand-send payout, in hours. 0.0 when there are none.
    """

    held_total: int
    awaiting_manual_send: int
    held_unverified: int
    oldest_manual_at: datetime.datetime | None
    oldest_manual_age_hours: float
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        held_total = self.held_total

        awaiting_manual_send = self.awaiting_manual_send

        held_unverified = self.held_unverified

        oldest_manual_at: None | str
        if isinstance(self.oldest_manual_at, datetime.datetime):
            oldest_manual_at = self.oldest_manual_at.isoformat()
        else:
            oldest_manual_at = self.oldest_manual_at

        oldest_manual_age_hours = self.oldest_manual_age_hours

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "held_total": held_total,
                "awaiting_manual_send": awaiting_manual_send,
                "held_unverified": held_unverified,
                "oldest_manual_at": oldest_manual_at,
                "oldest_manual_age_hours": oldest_manual_age_hours,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        held_total = d.pop("held_total")

        awaiting_manual_send = d.pop("awaiting_manual_send")

        held_unverified = d.pop("held_unverified")

        def _parse_oldest_manual_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                oldest_manual_at_type_0 = datetime.datetime.fromisoformat(data)

                return oldest_manual_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        oldest_manual_at = _parse_oldest_manual_at(d.pop("oldest_manual_at"))

        oldest_manual_age_hours = d.pop("oldest_manual_age_hours")

        marketplace_payout_queue_summary = cls(
            held_total=held_total,
            awaiting_manual_send=awaiting_manual_send,
            held_unverified=held_unverified,
            oldest_manual_at=oldest_manual_at,
            oldest_manual_age_hours=oldest_manual_age_hours,
        )

        marketplace_payout_queue_summary.additional_properties = d
        return marketplace_payout_queue_summary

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
