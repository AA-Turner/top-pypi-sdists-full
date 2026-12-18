from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="SeoAutopilotListingSummary")


@_attrs_define
class SeoAutopilotListingSummary:
    """Counts over ALL the org's listings (not just the page), for the summary strip.

    Attributes:
        total (int): every listing of the org (progress line)
        needs_you (int): listings with a step only the customer can take
        on_it (int): listings we are still working on
        done (int): live or already there
        not_for_you (int): skipped or refused, with a reason
        minutes (int): Summed minutes of every open step only the customer can take.
        planned (int): planned: not attempted yet
        submitted (int): submitting, awaiting_verification, needs_human or verified: sent, not live yet
        live (int): live or existing
        team (int): listings with an open step our team is taking
    """

    total: int
    needs_you: int
    on_it: int
    done: int
    not_for_you: int
    minutes: int
    planned: int
    submitted: int
    live: int
    team: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        total = self.total

        needs_you = self.needs_you

        on_it = self.on_it

        done = self.done

        not_for_you = self.not_for_you

        minutes = self.minutes

        planned = self.planned

        submitted = self.submitted

        live = self.live

        team = self.team

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "total": total,
                "needs_you": needs_you,
                "on_it": on_it,
                "done": done,
                "not_for_you": not_for_you,
                "minutes": minutes,
                "planned": planned,
                "submitted": submitted,
                "live": live,
                "team": team,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        total = d.pop("total")

        needs_you = d.pop("needs_you")

        on_it = d.pop("on_it")

        done = d.pop("done")

        not_for_you = d.pop("not_for_you")

        minutes = d.pop("minutes")

        planned = d.pop("planned")

        submitted = d.pop("submitted")

        live = d.pop("live")

        team = d.pop("team")

        seo_autopilot_listing_summary = cls(
            total=total,
            needs_you=needs_you,
            on_it=on_it,
            done=done,
            not_for_you=not_for_you,
            minutes=minutes,
            planned=planned,
            submitted=submitted,
            live=live,
            team=team,
        )

        seo_autopilot_listing_summary.additional_properties = d
        return seo_autopilot_listing_summary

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
