from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.visibility_rank_history_point_position_basis import VisibilityRankHistoryPointPositionBasis
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.visibility_rank_history_point_positions import VisibilityRankHistoryPointPositions


T = TypeVar("T", bound="VisibilityRankHistoryPoint")


@_attrs_define
class VisibilityRankHistoryPoint:
    """
    Attributes:
        id (UUID):
        started_at (datetime.datetime):
        finished_at (datetime.datetime):
        positions (VisibilityRankHistoryPointPositions): Phrase key to position; null is a gap, never zero.
        best_position (float | None):
        average_position (float | None):
        ranking (int | None):
        page_one (int | None):
        top_three (int | None):
        ai_overviews_seen (int | None):
        ai_overviews_citing_us (int | None):
        ai_mode_seen (int | None):
        ai_mode_citing_us (int | None):
        phrases_absent (int): Phrases this run searched to the end and did not find the site for. A run whose positions
            are all null with phrases_absent above zero measured "not in the results", which is a reading, not a gap.
        position_basis (VisibilityRankHistoryPointPositionBasis | Unset): What this run's positions count. organic is
            the place among Google's organic results (every run since 2026-12-17). page is a run stored before then, which
            counted AI Overviews, featured snippets and other result blocks as places, so its positions read equal to or
            higher than the organic place on the same page. A chart that spans both shows a one-time step at the change that
            is not a movement.
    """

    id: UUID
    started_at: datetime.datetime
    finished_at: datetime.datetime
    positions: VisibilityRankHistoryPointPositions
    best_position: float | None
    average_position: float | None
    ranking: int | None
    page_one: int | None
    top_three: int | None
    ai_overviews_seen: int | None
    ai_overviews_citing_us: int | None
    ai_mode_seen: int | None
    ai_mode_citing_us: int | None
    phrases_absent: int
    position_basis: VisibilityRankHistoryPointPositionBasis | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        started_at = self.started_at.isoformat()

        finished_at = self.finished_at.isoformat()

        positions = self.positions.to_dict()

        best_position: float | None
        best_position = self.best_position

        average_position: float | None
        average_position = self.average_position

        ranking: int | None
        ranking = self.ranking

        page_one: int | None
        page_one = self.page_one

        top_three: int | None
        top_three = self.top_three

        ai_overviews_seen: int | None
        ai_overviews_seen = self.ai_overviews_seen

        ai_overviews_citing_us: int | None
        ai_overviews_citing_us = self.ai_overviews_citing_us

        ai_mode_seen: int | None
        ai_mode_seen = self.ai_mode_seen

        ai_mode_citing_us: int | None
        ai_mode_citing_us = self.ai_mode_citing_us

        phrases_absent = self.phrases_absent

        position_basis: str | Unset = UNSET
        if not isinstance(self.position_basis, Unset):
            position_basis = self.position_basis.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "started_at": started_at,
                "finished_at": finished_at,
                "positions": positions,
                "best_position": best_position,
                "average_position": average_position,
                "ranking": ranking,
                "page_one": page_one,
                "top_three": top_three,
                "ai_overviews_seen": ai_overviews_seen,
                "ai_overviews_citing_us": ai_overviews_citing_us,
                "ai_mode_seen": ai_mode_seen,
                "ai_mode_citing_us": ai_mode_citing_us,
                "phrases_absent": phrases_absent,
            }
        )
        if position_basis is not UNSET:
            field_dict["position_basis"] = position_basis

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.visibility_rank_history_point_positions import VisibilityRankHistoryPointPositions  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        started_at = datetime.datetime.fromisoformat(d.pop("started_at"))

        finished_at = datetime.datetime.fromisoformat(d.pop("finished_at"))

        positions = VisibilityRankHistoryPointPositions.from_dict(d.pop("positions"))

        def _parse_best_position(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        best_position = _parse_best_position(d.pop("best_position"))

        def _parse_average_position(data: object) -> float | None:
            if data is None:
                return data
            return cast(float | None, data)

        average_position = _parse_average_position(d.pop("average_position"))

        def _parse_ranking(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ranking = _parse_ranking(d.pop("ranking"))

        def _parse_page_one(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        page_one = _parse_page_one(d.pop("page_one"))

        def _parse_top_three(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        top_three = _parse_top_three(d.pop("top_three"))

        def _parse_ai_overviews_seen(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ai_overviews_seen = _parse_ai_overviews_seen(d.pop("ai_overviews_seen"))

        def _parse_ai_overviews_citing_us(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ai_overviews_citing_us = _parse_ai_overviews_citing_us(d.pop("ai_overviews_citing_us"))

        def _parse_ai_mode_seen(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ai_mode_seen = _parse_ai_mode_seen(d.pop("ai_mode_seen"))

        def _parse_ai_mode_citing_us(data: object) -> int | None:
            if data is None:
                return data
            return cast(int | None, data)

        ai_mode_citing_us = _parse_ai_mode_citing_us(d.pop("ai_mode_citing_us"))

        phrases_absent = d.pop("phrases_absent")

        _position_basis = d.pop("position_basis", UNSET)
        position_basis: VisibilityRankHistoryPointPositionBasis | Unset
        if isinstance(_position_basis, Unset):
            position_basis = UNSET
        else:
            position_basis = VisibilityRankHistoryPointPositionBasis(_position_basis)

        visibility_rank_history_point = cls(
            id=id,
            started_at=started_at,
            finished_at=finished_at,
            positions=positions,
            best_position=best_position,
            average_position=average_position,
            ranking=ranking,
            page_one=page_one,
            top_three=top_three,
            ai_overviews_seen=ai_overviews_seen,
            ai_overviews_citing_us=ai_overviews_citing_us,
            ai_mode_seen=ai_mode_seen,
            ai_mode_citing_us=ai_mode_citing_us,
            phrases_absent=phrases_absent,
            position_basis=position_basis,
        )

        visibility_rank_history_point.additional_properties = d
        return visibility_rank_history_point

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
