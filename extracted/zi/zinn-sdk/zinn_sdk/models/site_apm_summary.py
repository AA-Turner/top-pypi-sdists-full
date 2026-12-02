from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define

from ..models.site_apm_summary_enrolment_state import SiteApmSummaryEnrolmentState

if TYPE_CHECKING:
    from ..models.site_apm_hotspot import SiteApmHotspot
    from ..models.site_apm_timeline_point import SiteApmTimelinePoint
    from ..models.site_apm_transaction import SiteApmTransaction


T = TypeVar("T", bound="SiteApmSummary")


@_attrs_define
class SiteApmSummary:
    """Everything the APM panel renders, in one response.

    ⛔ One payload rather than four endpoints, because the screen draws four panels at once and four round trips on an
    interactive path is what §2.16 forbids — and because `enrolment_state` must arrive WITH the data, so a screen
    showing nothing can say why.

        Attributes:
            tracing (bool): Whether the server is currently profiling this site.
            enrolment_state (SiteApmSummaryEnrolmentState): Why there may be no data. `unknown` — not collected yet.
                `enrolled` — collected, and the site was genuinely quiet. `refused` — the server would not start profiling.
                `unsupported` — hosting that cannot profile at all.
            enrolment_detail (str): The server's own sentence when it refused; empty otherwise.
            last_collected_at (datetime.datetime | None): When we last harvested this site, or null if never.
            window_hours (int): The period these aggregates cover.
            p95_duration_ms (int | None): The 95th percentile of PHP time across EVERY request traced for this site in the
                window, in milliseconds.

                ⚠️ This is the customer's OWN traffic. It is a different quantity from `/v1/sites/{siteId}/vitals`'s `ttfb_ms`,
                which is a Lighthouse LAB measurement from one synthetic run — a surface presenting both as "speed" is §2.54's
                adjacent-question defect, so the label must say which is which.

                ⛔ `null` means *not enough traffic to state a percentile*, never zero.
            p95_sample_count (int): How many requests `p95_duration_ms` was computed over. Shipped WITH it, always: a p95
                over 30 requests and one over 30,000 are indistinguishable on screen otherwise (§2.44).
            transactions (list[SiteApmTransaction]): Pages ranked by total PHP time, heaviest first.
            hotspots (list[SiteApmHotspot]): Plugins, functions and queries ranked by total PHP time.
            timeline (list[SiteApmTimelinePoint]): PHP execution time by hour, oldest first.
    """

    tracing: bool
    enrolment_state: SiteApmSummaryEnrolmentState
    enrolment_detail: str
    last_collected_at: datetime.datetime | None
    window_hours: int
    p95_duration_ms: int | None
    p95_sample_count: int
    transactions: list[SiteApmTransaction]
    hotspots: list[SiteApmHotspot]
    timeline: list[SiteApmTimelinePoint]

    def to_dict(self) -> dict[str, Any]:
        tracing = self.tracing

        enrolment_state = self.enrolment_state.value

        enrolment_detail = self.enrolment_detail

        last_collected_at: None | str
        if isinstance(self.last_collected_at, datetime.datetime):
            last_collected_at = self.last_collected_at.isoformat()
        else:
            last_collected_at = self.last_collected_at

        window_hours = self.window_hours

        p95_duration_ms: int | None
        p95_duration_ms = self.p95_duration_ms

        p95_sample_count = self.p95_sample_count

        transactions = []
        for transactions_item_data in self.transactions:
            transactions_item = transactions_item_data.to_dict()
            transactions.append(transactions_item)

        hotspots = []
        for hotspots_item_data in self.hotspots:
            hotspots_item = hotspots_item_data.to_dict()
            hotspots.append(hotspots_item)

        timeline = []
        for timeline_item_data in self.timeline:
            timeline_item = timeline_item_data.to_dict()
            timeline.append(timeline_item)

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "tracing": tracing,
                "enrolment_state": enrolment_state,
                "enrolment_detail": enrolment_detail,
                "last_collected_at": last_collected_at,
                "window_hours": window_hours,
                "p95_duration_ms": p95_duration_ms,
                "p95_sample_count": p95_sample_count,
                "transactions": transactions,
                "hotspots": hotspots,
                "timeline": timeline,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.site_apm_hotspot import SiteApmHotspot  # noqa: PLC0415
        from ..models.site_apm_timeline_point import SiteApmTimelinePoint  # noqa: PLC0415
        from ..models.site_apm_transaction import SiteApmTransaction  # noqa: PLC0415

        d = dict(src_dict)
        tracing = d.pop("tracing")

        enrolment_state = SiteApmSummaryEnrolmentState(d.pop("enrolment_state"))

        enrolment_detail = d.pop("enrolment_detail")

        def _parse_last_collected_at(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                last_collected_at_type_0 = datetime.datetime.fromisoformat(data)

                return last_collected_at_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        last_collected_at = _parse_last_collected_at(d.pop("last_collected_at"))

        window_hours = d.pop("window_hours")

        def _parse_p95_duration_ms(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        p95_duration_ms = _parse_p95_duration_ms(d.pop("p95_duration_ms"))

        p95_sample_count = d.pop("p95_sample_count")

        transactions = []
        _transactions = d.pop("transactions")
        for transactions_item_data in _transactions:
            transactions_item = SiteApmTransaction.from_dict(transactions_item_data)

            transactions.append(transactions_item)

        hotspots = []
        _hotspots = d.pop("hotspots")
        for hotspots_item_data in _hotspots:
            hotspots_item = SiteApmHotspot.from_dict(hotspots_item_data)

            hotspots.append(hotspots_item)

        timeline = []
        _timeline = d.pop("timeline")
        for timeline_item_data in _timeline:
            timeline_item = SiteApmTimelinePoint.from_dict(timeline_item_data)

            timeline.append(timeline_item)

        site_apm_summary = cls(
            tracing=tracing,
            enrolment_state=enrolment_state,
            enrolment_detail=enrolment_detail,
            last_collected_at=last_collected_at,
            window_hours=window_hours,
            p95_duration_ms=p95_duration_ms,
            p95_sample_count=p95_sample_count,
            transactions=transactions,
            hotspots=hotspots,
            timeline=timeline,
        )

        return site_apm_summary
