from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.site_event import SiteEvent
    from ..models.site_vitals_history_point import SiteVitalsHistoryPoint
    from ..models.site_vitals_opportunity import SiteVitalsOpportunity
    from ..models.speed_up_recommendation import SpeedUpRecommendation


T = TypeVar("T", bound="SiteVitalsHistory")


@_attrs_define
class SiteVitalsHistory:
    """A site's speed over time, everything that changed on it, and what we would recommend — in one payload (docs/85
    §4.1).

    **One response rather than three endpoints.** The chart cannot be drawn without both series, and a client fetching
    them separately would render markers belonging to a different window than its points.

        Attributes:
            points (list[SiteVitalsHistoryPoint]): Oldest → newest, so a chart renders it without reversing. Capped; when a
                site has more measurements than the cap, the **most recent** are returned — a chart that stopped before the
                change the customer came to look at would be worse than useless.
            events (list[SiteEvent]): Oldest → newest, on the same axis as `points`.
            stack_type (str): The site's configured stack — `static`, `php`, `wordpress`, `woocommerce`, `node`,
                `one_click`. Decides which advice and which events apply: a static site must never be given WordPress advice,
                which is what happened before the vitals path branched on this at all (docs/85 §5).
            stack_packs (list[str]): What the newest lab run detected. Resolves `one_click`, which is a container for
                "whatever the customer installed" and therefore knows nothing about itself.
            opportunities (list[SiteVitalsOpportunity]): The newest lab run's opportunities. On a customer surface these are
                the same rows `getSiteVitals` returns; on the staff surface they additionally include `owner: platform` audits,
                which is the only place our own TTFB findings are visible to anyone.
            recommendation (SpeedUpRecommendation): Which optimisation tier to lead with for this site, and the evidence for
                it (docs/85 §7).

                Before this, the speed-up offer fired on a traffic-light band alone while the platform stored ranked,
                quantified, priced-in-milliseconds opportunities and read none of them.
    """

    points: list[SiteVitalsHistoryPoint]
    events: list[SiteEvent]
    stack_type: str
    stack_packs: list[str]
    opportunities: list[SiteVitalsOpportunity]
    recommendation: SpeedUpRecommendation
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        points = []
        for points_item_data in self.points:
            points_item = points_item_data.to_dict()
            points.append(points_item)

        events = []
        for events_item_data in self.events:
            events_item = events_item_data.to_dict()
            events.append(events_item)

        stack_type = self.stack_type

        stack_packs = self.stack_packs

        opportunities = []
        for opportunities_item_data in self.opportunities:
            opportunities_item = opportunities_item_data.to_dict()
            opportunities.append(opportunities_item)

        recommendation = self.recommendation.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "points": points,
                "events": events,
                "stack_type": stack_type,
                "stack_packs": stack_packs,
                "opportunities": opportunities,
                "recommendation": recommendation,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_event import SiteEvent  # noqa: PLC0415
        from ..models.site_vitals_history_point import SiteVitalsHistoryPoint  # noqa: PLC0415
        from ..models.site_vitals_opportunity import SiteVitalsOpportunity  # noqa: PLC0415
        from ..models.speed_up_recommendation import SpeedUpRecommendation  # noqa: PLC0415

        d = dict(src_dict)
        points = []
        _points = d.pop("points")
        for points_item_data in _points:
            points_item = SiteVitalsHistoryPoint.from_dict(points_item_data)

            points.append(points_item)

        events = []
        _events = d.pop("events")
        for events_item_data in _events:
            events_item = SiteEvent.from_dict(events_item_data)

            events.append(events_item)

        stack_type = d.pop("stack_type")

        stack_packs = cast(list[str], d.pop("stack_packs"))

        opportunities = []
        _opportunities = d.pop("opportunities")
        for opportunities_item_data in _opportunities:
            opportunities_item = SiteVitalsOpportunity.from_dict(opportunities_item_data)

            opportunities.append(opportunities_item)

        recommendation = SpeedUpRecommendation.from_dict(d.pop("recommendation"))

        site_vitals_history = cls(
            points=points,
            events=events,
            stack_type=stack_type,
            stack_packs=stack_packs,
            opportunities=opportunities,
            recommendation=recommendation,
        )

        site_vitals_history.additional_properties = d
        return site_vitals_history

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
