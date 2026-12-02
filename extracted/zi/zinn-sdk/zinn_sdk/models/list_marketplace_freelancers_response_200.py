from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_freelancer import MarketplaceFreelancer


T = TypeVar("T", bound="ListMarketplaceFreelancersResponse200")


@_attrs_define
class ListMarketplaceFreelancersResponse200:
    """
    Attributes:
        data (list[MarketplaceFreelancer]):
        next_cursor (str):
    """

    data: list[MarketplaceFreelancer]
    next_cursor: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        next_cursor = self.next_cursor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "next_cursor": next_cursor,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_freelancer import MarketplaceFreelancer  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplaceFreelancer.from_dict(data_item_data)

            data.append(data_item)

        next_cursor = d.pop("next_cursor")

        list_marketplace_freelancers_response_200 = cls(
            data=data,
            next_cursor=next_cursor,
        )

        list_marketplace_freelancers_response_200.additional_properties = d
        return list_marketplace_freelancers_response_200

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
