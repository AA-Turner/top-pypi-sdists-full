from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="CampaignSkipCounts")


@_attrs_define
class CampaignSkipCounts:
    """⛔ Every skip counted separately and never silent, and **every one is present even when it is zero**. "4,127
    recipients, 312 skipped — not in good standing" is rendered from these, never recomputed by the client: a total with
    no breakdown is indistinguishable from an audience nobody could see, and a counter that disappears at zero is
    indistinguishable from a fence that never ran.

        Attributes:
            not_in_good_standing (int):
            unsubscribed (int):
            channel_muted (int):
            no_destination (int):
            no_marketing_consent (int): People the soft opt-in does not cover — a trial that never converted, an imported
                contact. ⛔ Its own counter rather than folded into `unsubscribed`: "chose to leave" and "never qualified" are
                different facts and only one is a marketing problem anybody can act on. Expect a large value with `total: 0` on
                a fresh estate — that is the fence working, not a failed query.
    """

    not_in_good_standing: int
    unsubscribed: int
    channel_muted: int
    no_destination: int
    no_marketing_consent: int

    def to_dict(self) -> dict[str, Any]:
        not_in_good_standing = self.not_in_good_standing

        unsubscribed = self.unsubscribed

        channel_muted = self.channel_muted

        no_destination = self.no_destination

        no_marketing_consent = self.no_marketing_consent

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "not_in_good_standing": not_in_good_standing,
                "unsubscribed": unsubscribed,
                "channel_muted": channel_muted,
                "no_destination": no_destination,
                "no_marketing_consent": no_marketing_consent,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        not_in_good_standing = d.pop("not_in_good_standing")

        unsubscribed = d.pop("unsubscribed")

        channel_muted = d.pop("channel_muted")

        no_destination = d.pop("no_destination")

        no_marketing_consent = d.pop("no_marketing_consent")

        campaign_skip_counts = cls(
            not_in_good_standing=not_in_good_standing,
            unsubscribed=unsubscribed,
            channel_muted=channel_muted,
            no_destination=no_destination,
            no_marketing_consent=no_marketing_consent,
        )

        return campaign_skip_counts
