from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.visibility_metric_history_point_series import VisibilityMetricHistoryPointSeries
    from ..models.visibility_metric_history_point_values import VisibilityMetricHistoryPointValues


T = TypeVar("T", bound="VisibilityMetricHistoryPoint")


@_attrs_define
class VisibilityMetricHistoryPoint:
    """
    Attributes:
        id (UUID):
        started_at (datetime.datetime):
        finished_at (datetime.datetime):
        market (int | None): Domain score only: the market's location code, null for worldwide (and for the other
            tools).
        values (VisibilityMetricHistoryPointValues): The run's counters. Domain score: organic_traffic,
            organic_keywords, traffic_value_minor. Backlinks: referring_domains, backlinks, net_referring_domains,
            new_referring_domains, lost_referring_domains, nofollow_referring_domains, spam_score, rank. Brand mentions:
            paid_checks. null is a gap, never zero.
        series (VisibilityMetricHistoryPointSeries): Brand mentions only: phrase key to its counts in this run (total,
            positive, neutral, negative); empty for the other tools.
    """

    id: UUID
    started_at: datetime.datetime
    finished_at: datetime.datetime
    market: int | None
    values: VisibilityMetricHistoryPointValues
    series: VisibilityMetricHistoryPointSeries
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        started_at = self.started_at.isoformat()

        finished_at = self.finished_at.isoformat()

        market: int | None
        market = self.market

        values = self.values.to_dict()

        series = self.series.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "started_at": started_at,
                "finished_at": finished_at,
                "market": market,
                "values": values,
                "series": series,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_metric_history_point_series import VisibilityMetricHistoryPointSeries  # noqa: PLC0415
        from ..models.visibility_metric_history_point_values import VisibilityMetricHistoryPointValues  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        finished_at = datetime.datetime.fromisoformat(d.pop("finished_at"))

        def _parse_market(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        market = _parse_market(d.pop("market"))

        values = VisibilityMetricHistoryPointValues.from_dict(d.pop("values"))

        series = VisibilityMetricHistoryPointSeries.from_dict(d.pop("series"))

        visibility_metric_history_point = cls(
            id=id,
            started_at=started_at,
            finished_at=finished_at,
            market=market,
            values=values,
            series=series,
        )

        visibility_metric_history_point.additional_properties = d
        return visibility_metric_history_point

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
