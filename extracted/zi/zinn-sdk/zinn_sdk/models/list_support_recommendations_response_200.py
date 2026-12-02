from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.list_support_recommendations_response_200_counts import ListSupportRecommendationsResponse200Counts
    from ..models.list_support_recommendations_response_200_fleet_default_candidates import (
        ListSupportRecommendationsResponse200FleetDefaultCandidates,
    )
    from ..models.page_meta import PageMeta
    from ..models.support_recommendation import SupportRecommendation


T = TypeVar("T", bound="ListSupportRecommendationsResponse200")


@_attrs_define
class ListSupportRecommendationsResponse200:
    """
    Attributes:
        data (list[SupportRecommendation]):
        page (PageMeta):
        counts (ListSupportRecommendationsResponse200Counts): Row count per state, across the whole table.
        fleet_default_candidates (ListSupportRecommendationsResponse200FleetDefaultCandidates | Unset): Finding code →
            how many distinct sites have shown it recently. A non-empty entry is a platform default to fix, not a ticket to
            answer.
    """

    data: list[SupportRecommendation]
    page: PageMeta
    counts: ListSupportRecommendationsResponse200Counts
    fleet_default_candidates: ListSupportRecommendationsResponse200FleetDefaultCandidates | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        page = self.page.to_dict()

        counts = self.counts.to_dict()

        fleet_default_candidates: dict[str, Any] | Unset = UNSET
        if not isinstance(self.fleet_default_candidates, Unset):
            fleet_default_candidates = self.fleet_default_candidates.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "page": page,
                "counts": counts,
            }
        )
        if fleet_default_candidates is not UNSET:
            field_dict["fleet_default_candidates"] = fleet_default_candidates

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.list_support_recommendations_response_200_counts import (
            ListSupportRecommendationsResponse200Counts,  # noqa: PLC0415
        )
        from ..models.list_support_recommendations_response_200_fleet_default_candidates import (
            ListSupportRecommendationsResponse200FleetDefaultCandidates,  # noqa: PLC0415
        )
        from ..models.page_meta import PageMeta  # noqa: PLC0415
        from ..models.support_recommendation import SupportRecommendation  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = SupportRecommendation.from_dict(data_item_data)

            data.append(data_item)

        page = PageMeta.from_dict(d.pop("page"))

        counts = ListSupportRecommendationsResponse200Counts.from_dict(d.pop("counts"))

        _fleet_default_candidates = d.pop("fleet_default_candidates", UNSET)
        fleet_default_candidates: ListSupportRecommendationsResponse200FleetDefaultCandidates | Unset
        if isinstance(_fleet_default_candidates, Unset):
            fleet_default_candidates = UNSET
        else:
            fleet_default_candidates = ListSupportRecommendationsResponse200FleetDefaultCandidates.from_dict(
                _fleet_default_candidates
            )

        list_support_recommendations_response_200 = cls(
            data=data,
            page=page,
            counts=counts,
            fleet_default_candidates=fleet_default_candidates,
        )

        list_support_recommendations_response_200.additional_properties = d
        return list_support_recommendations_response_200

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
