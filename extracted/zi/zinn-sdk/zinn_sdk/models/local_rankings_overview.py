from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.local_business_summary import LocalBusinessSummary
    from ..models.local_rankings_overview_allowances import LocalRankingsOverviewAllowances


T = TypeVar("T", bound="LocalRankingsOverview")


@_attrs_define
class LocalRankingsOverview:
    """
    Attributes:
        entitled (bool): Whether the org holds Local Rankings.
        allowances (LocalRankingsOverviewAllowances):
        businesses (list[LocalBusinessSummary]):
    """

    entitled: bool
    allowances: LocalRankingsOverviewAllowances
    businesses: list[LocalBusinessSummary]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        entitled = self.entitled

        allowances = self.allowances.to_dict()

        businesses = []
        for businesses_item_data in self.businesses:
            businesses_item = businesses_item_data.to_dict()
            businesses.append(businesses_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "entitled": entitled,
                "allowances": allowances,
                "businesses": businesses,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.local_business_summary import LocalBusinessSummary  # noqa: PLC0415
        from ..models.local_rankings_overview_allowances import LocalRankingsOverviewAllowances  # noqa: PLC0415

        d = dict(src_dict)
        entitled = d.pop("entitled")

        allowances = LocalRankingsOverviewAllowances.from_dict(d.pop("allowances"))

        businesses = []
        _businesses = d.pop("businesses")
        for businesses_item_data in _businesses:
            businesses_item = LocalBusinessSummary.from_dict(businesses_item_data)

            businesses.append(businesses_item)

        local_rankings_overview = cls(
            entitled=entitled,
            allowances=allowances,
            businesses=businesses,
        )

        local_rankings_overview.additional_properties = d
        return local_rankings_overview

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
