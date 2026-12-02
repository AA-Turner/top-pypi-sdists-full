from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.commission_rate import CommissionRate
    from ..models.marketplace_choice import MarketplaceChoice


T = TypeVar("T", bound="CommissionRateList")


@_attrs_define
class CommissionRateList:
    """
    Attributes:
        data (list[CommissionRate]):
        total (int):
        scopes (list[MarketplaceChoice]):
        max_rate_bps (int): 100%, in basis points. A commission cannot exceed the sale. Example: 10000.
    """

    data: list[CommissionRate]
    total: int
    scopes: list[MarketplaceChoice]
    max_rate_bps: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        total = self.total

        scopes = []
        for scopes_item_data in self.scopes:
            scopes_item = scopes_item_data.to_dict()
            scopes.append(scopes_item)

        max_rate_bps = self.max_rate_bps

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "data": data,
                "total": total,
                "scopes": scopes,
                "max_rate_bps": max_rate_bps,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.commission_rate import CommissionRate  # noqa: PLC0415
        from ..models.marketplace_choice import MarketplaceChoice  # noqa: PLC0415

        d = dict(src_dict)
        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = CommissionRate.from_dict(data_item_data)

            data.append(data_item)

        total = d.pop("total")

        scopes = []
        _scopes = d.pop("scopes")
        for scopes_item_data in _scopes:
            scopes_item = MarketplaceChoice.from_dict(scopes_item_data)

            scopes.append(scopes_item)

        max_rate_bps = d.pop("max_rate_bps")

        commission_rate_list = cls(
            data=data,
            total=total,
            scopes=scopes,
            max_rate_bps=max_rate_bps,
        )

        commission_rate_list.additional_properties = d
        return commission_rate_list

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
