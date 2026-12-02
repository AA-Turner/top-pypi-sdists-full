from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_metric_history_kind import VisibilityMetricHistoryKind

if TYPE_CHECKING:
    from ..models.visibility_metric_history_phrases_item import VisibilityMetricHistoryPhrasesItem
    from ..models.visibility_metric_history_point import VisibilityMetricHistoryPoint


T = TypeVar("T", bound="VisibilityMetricHistory")


@_attrs_define
class VisibilityMetricHistory:
    """
    Attributes:
        kind (VisibilityMetricHistoryKind):
        points (list[VisibilityMetricHistoryPoint]): Newest first.
        phrases (list[VisibilityMetricHistoryPhrasesItem]): Brand mentions only; the phrase text for every key on this
            page.
        next_before (datetime.datetime | None): Pass as `before` for the next page; null when this page is the last.
    """

    kind: VisibilityMetricHistoryKind
    points: list[VisibilityMetricHistoryPoint]
    phrases: list[VisibilityMetricHistoryPhrasesItem]
    next_before: datetime.datetime | None
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        points = []
        for points_item_data in self.points:
            points_item = points_item_data.to_dict()
            points.append(points_item)

        phrases = []
        for phrases_item_data in self.phrases:
            phrases_item = phrases_item_data.to_dict()
            phrases.append(phrases_item)

        next_before: None | str
        if isinstance(self.next_before, datetime.datetime):
            next_before = self.next_before.isoformat()
        else:
            next_before = self.next_before

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "points": points,
                "phrases": phrases,
                "next_before": next_before,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_metric_history_phrases_item import VisibilityMetricHistoryPhrasesItem  # noqa: PLC0415
        from ..models.visibility_metric_history_point import VisibilityMetricHistoryPoint  # noqa: PLC0415

        d = dict(src_dict)
        kind = VisibilityMetricHistoryKind(d.pop("kind"))

        points = []
        _points = d.pop("points")
        for points_item_data in _points:
            points_item = VisibilityMetricHistoryPoint.from_dict(points_item_data)

            points.append(points_item)

        phrases = []
        _phrases = d.pop("phrases")
        for phrases_item_data in _phrases:
            phrases_item = VisibilityMetricHistoryPhrasesItem.from_dict(phrases_item_data)

            phrases.append(phrases_item)

        def _parse_next_before(data: object) -> datetime.datetime | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                next_before_type_0 = datetime.datetime.fromisoformat(data)

                return next_before_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.datetime | None, data)

        next_before = _parse_next_before(d.pop("next_before"))

        visibility_metric_history = cls(
            kind=kind,
            points=points,
            phrases=phrases,
            next_before=next_before,
        )

        visibility_metric_history.additional_properties = d
        return visibility_metric_history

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
