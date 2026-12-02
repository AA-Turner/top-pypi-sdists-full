from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.agency_seo_site_scores_index_type_0 import AgencySeoSiteScoresIndexType0


T = TypeVar("T", bound="AgencySeoSiteScores")


@_attrs_define
class AgencySeoSiteScores:
    """
    Attributes:
        rank_tracked (int | Unset):
        rank_top10 (int | Unset):
        rank_average (float | None | Unset):
        onpage_score (int | None | Unset):
        ai_score (int | None | Unset):
        backlinks_domains (int | None | Unset):
        measured_at (datetime.datetime | Unset):
        index (AgencySeoSiteScoresIndexType0 | None | Unset):
    """

    rank_tracked: int | Unset = UNSET
    rank_top10: int | Unset = UNSET
    rank_average: float | None | Unset = UNSET
    onpage_score: int | None | Unset = UNSET
    ai_score: int | None | Unset = UNSET
    backlinks_domains: int | None | Unset = UNSET
    measured_at: datetime.datetime | Unset = UNSET
    index: AgencySeoSiteScoresIndexType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.agency_seo_site_scores_index_type_0 import AgencySeoSiteScoresIndexType0  # noqa: PLC0415

        rank_tracked = self.rank_tracked

        rank_top10 = self.rank_top10

        rank_average: float | None | Unset
        if isinstance(self.rank_average, Unset):
            rank_average = UNSET
        else:
            rank_average = self.rank_average

        onpage_score: int | None | Unset
        if isinstance(self.onpage_score, Unset):
            onpage_score = UNSET
        else:
            onpage_score = self.onpage_score

        ai_score: int | None | Unset
        if isinstance(self.ai_score, Unset):
            ai_score = UNSET
        else:
            ai_score = self.ai_score

        backlinks_domains: int | None | Unset
        if isinstance(self.backlinks_domains, Unset):
            backlinks_domains = UNSET
        else:
            backlinks_domains = self.backlinks_domains

        measured_at: str | Unset = UNSET
        if not isinstance(self.measured_at, Unset):
            measured_at = self.measured_at.isoformat()

        index: dict[str, Any] | None | Unset
        if isinstance(self.index, Unset):
            index = UNSET
        elif isinstance(self.index, AgencySeoSiteScoresIndexType0):
            index = self.index.to_dict()
        else:
            index = self.index

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if rank_tracked is not UNSET:
            field_dict["rank_tracked"] = rank_tracked
        if rank_top10 is not UNSET:
            field_dict["rank_top10"] = rank_top10
        if rank_average is not UNSET:
            field_dict["rank_average"] = rank_average
        if onpage_score is not UNSET:
            field_dict["onpage_score"] = onpage_score
        if ai_score is not UNSET:
            field_dict["ai_score"] = ai_score
        if backlinks_domains is not UNSET:
            field_dict["backlinks_domains"] = backlinks_domains
        if measured_at is not UNSET:
            field_dict["measured_at"] = measured_at
        if index is not UNSET:
            field_dict["index"] = index

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.agency_seo_site_scores_index_type_0 import AgencySeoSiteScoresIndexType0  # noqa: PLC0415

        d = dict(src_dict)
        rank_tracked = d.pop("rank_tracked", UNSET)

        rank_top10 = d.pop("rank_top10", UNSET)

        def _parse_rank_average(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        rank_average = _parse_rank_average(d.pop("rank_average", UNSET))

        def _parse_onpage_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        onpage_score = _parse_onpage_score(d.pop("onpage_score", UNSET))

        def _parse_ai_score(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        ai_score = _parse_ai_score(d.pop("ai_score", UNSET))

        def _parse_backlinks_domains(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        backlinks_domains = _parse_backlinks_domains(d.pop("backlinks_domains", UNSET))

        _measured_at = d.pop("measured_at", UNSET)
        measured_at: datetime.datetime | Unset
        if isinstance(_measured_at, Unset):
            measured_at = UNSET
        else:
            measured_at = datetime.datetime.fromisoformat(_measured_at)

        def _parse_index(data: object) -> AgencySeoSiteScoresIndexType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                index_type_0 = AgencySeoSiteScoresIndexType0.from_dict(data)

                return index_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgencySeoSiteScoresIndexType0 | None | Unset, data)

        index = _parse_index(d.pop("index", UNSET))

        agency_seo_site_scores = cls(
            rank_tracked=rank_tracked,
            rank_top10=rank_top10,
            rank_average=rank_average,
            onpage_score=onpage_score,
            ai_score=ai_score,
            backlinks_domains=backlinks_domains,
            measured_at=measured_at,
            index=index,
        )

        agency_seo_site_scores.additional_properties = d
        return agency_seo_site_scores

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
