from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.list_ads_campaign_objectives_response_200_kinds_item import ListAdsCampaignObjectivesResponse200KindsItem

if TYPE_CHECKING:
    from ..models.ads_campaign_objective_row import AdsCampaignObjectiveRow


T = TypeVar("T", bound="ListAdsCampaignObjectivesResponse200")


@_attrs_define
class ListAdsCampaignObjectivesResponse200:
    """
    Attributes:
        data (list[AdsCampaignObjectiveRow]):
        kinds (list[ListAdsCampaignObjectivesResponse200KindsItem]):
    """

    data: list[AdsCampaignObjectiveRow]
    kinds: list[ListAdsCampaignObjectivesResponse200KindsItem]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "kinds": kinds,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.ads_campaign_objective_row import AdsCampaignObjectiveRow  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = AdsCampaignObjectiveRow.from_dict(data_item_data)

            data.append(data_item)

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = ListAdsCampaignObjectivesResponse200KindsItem(kinds_item_data)

            kinds.append(kinds_item)

        list_ads_campaign_objectives_response_200 = cls(
            data=data,
            kinds=kinds,
        )

        list_ads_campaign_objectives_response_200.additional_properties = d
        return list_ads_campaign_objectives_response_200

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
