from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_account_checks_recommendations_data_item import AdsAccountChecksRecommendationsDataItem
    from ..models.ads_account_checks_recommendations_totals import AdsAccountChecksRecommendationsTotals


T = TypeVar("T", bound="AdsAccountChecksRecommendations")


@_attrs_define
class AdsAccountChecksRecommendations:
    """
    Attributes:
        totals (AdsAccountChecksRecommendationsTotals):
        data (list[AdsAccountChecksRecommendationsDataItem]):
    """

    totals: AdsAccountChecksRecommendationsTotals
    data: list[AdsAccountChecksRecommendationsDataItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        totals = self.totals.to_dict()

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "totals": totals,
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_account_checks_recommendations_data_item import AdsAccountChecksRecommendationsDataItem  # noqa: PLC0415
        from ..models.ads_account_checks_recommendations_totals import AdsAccountChecksRecommendationsTotals  # noqa: PLC0415

        d = dict(src_dict)
        totals = AdsAccountChecksRecommendationsTotals.from_dict(d.pop("totals"))

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsAccountChecksRecommendationsDataItem.from_dict(data_item_data)

            data.append(data_item)

        ads_account_checks_recommendations = cls(
            totals=totals,
            data=data,
        )

        ads_account_checks_recommendations.additional_properties = d
        return ads_account_checks_recommendations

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
