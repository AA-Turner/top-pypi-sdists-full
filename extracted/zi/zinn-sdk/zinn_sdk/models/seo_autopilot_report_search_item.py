from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.seo_autopilot_report_search_item_domain_score_type_0 import (
        SeoAutopilotReportSearchItemDomainScoreType0,
    )
    from ..models.seo_autopilot_report_search_item_rank_type_0 import SeoAutopilotReportSearchItemRankType0


T = TypeVar("T", bound="SeoAutopilotReportSearchItem")


@_attrs_define
class SeoAutopilotReportSearchItem:
    """
    Attributes:
        brand_id (UUID):
        domain (str):
        tracked (bool):
        rank (None | SeoAutopilotReportSearchItemRankType0):
        domain_score (None | SeoAutopilotReportSearchItemDomainScoreType0):
    """

    brand_id: UUID
    domain: str
    tracked: bool
    rank: None | SeoAutopilotReportSearchItemRankType0
    domain_score: None | SeoAutopilotReportSearchItemDomainScoreType0
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.seo_autopilot_report_search_item_domain_score_type_0 import (
            SeoAutopilotReportSearchItemDomainScoreType0,  # noqa: PLC0415
        )
        from ..models.seo_autopilot_report_search_item_rank_type_0 import SeoAutopilotReportSearchItemRankType0  # noqa: PLC0415

        brand_id = str(self.brand_id)

        domain = self.domain

        tracked = self.tracked

        rank: dict[str, Any] | None
        if isinstance(self.rank, SeoAutopilotReportSearchItemRankType0):
            rank = self.rank.to_dict()
        else:
            rank = self.rank

        domain_score: dict[str, Any] | None
        if isinstance(self.domain_score, SeoAutopilotReportSearchItemDomainScoreType0):
            domain_score = self.domain_score.to_dict()
        else:
            domain_score = self.domain_score

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "brand_id": brand_id,
                "domain": domain,
                "tracked": tracked,
                "rank": rank,
                "domain_score": domain_score,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.seo_autopilot_report_search_item_domain_score_type_0 import (
            SeoAutopilotReportSearchItemDomainScoreType0,  # noqa: PLC0415
        )
        from ..models.seo_autopilot_report_search_item_rank_type_0 import SeoAutopilotReportSearchItemRankType0  # noqa: PLC0415

        d = dict(src_dict)
        brand_id = UUID(d.pop("brand_id"))

        domain = d.pop("domain")

        tracked = d.pop("tracked")

        def _parse_rank(data: object) -> None | SeoAutopilotReportSearchItemRankType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                rank_type_0 = SeoAutopilotReportSearchItemRankType0.from_dict(data)

                return rank_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotReportSearchItemRankType0, data)

        rank = _parse_rank(d.pop("rank"))

        def _parse_domain_score(data: object) -> None | SeoAutopilotReportSearchItemDomainScoreType0:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                domain_score_type_0 = SeoAutopilotReportSearchItemDomainScoreType0.from_dict(data)

                return domain_score_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | SeoAutopilotReportSearchItemDomainScoreType0, data)

        domain_score = _parse_domain_score(d.pop("domain_score"))

        seo_autopilot_report_search_item = cls(
            brand_id=brand_id,
            domain=domain,
            tracked=tracked,
            rank=rank,
            domain_score=domain_score,
        )

        seo_autopilot_report_search_item.additional_properties = d
        return seo_autopilot_report_search_item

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
