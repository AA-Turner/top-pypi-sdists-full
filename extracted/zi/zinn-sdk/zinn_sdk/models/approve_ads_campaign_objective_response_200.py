from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.ads_campaign_objective_row import AdsCampaignObjectiveRow


T = TypeVar("T", bound="ApproveAdsCampaignObjectiveResponse200")


@_attrs_define
class ApproveAdsCampaignObjectiveResponse200:
    """
    Attributes:
        data (AdsCampaignObjectiveRow): One campaign's objective, its proposal and the judgement against it (za-184).
    """

    data: AdsCampaignObjectiveRow
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = self.data.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_campaign_objective_row import AdsCampaignObjectiveRow  # noqa: PLC0415

        d = dict(src_dict)
        data = AdsCampaignObjectiveRow.from_dict(d.pop("data"))

        approve_ads_campaign_objective_response_200 = cls(
            data=data,
        )

        approve_ads_campaign_objective_response_200.additional_properties = d
        return approve_ads_campaign_objective_response_200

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
