from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.marketplace_payout_method import MarketplacePayoutMethod
    from ..models.marketplace_payout_rail_option import MarketplacePayoutRailOption


T = TypeVar("T", bound="MarketplacePayoutMethodList")


@_attrs_define
class MarketplacePayoutMethodList:
    """
    Attributes:
        paid_as_credit (bool): ⚖️ Owner, 2026-10-25: Zinn® credit is every seller's default, set by us, until they add
            and confirm PayPal, bank or crypto. `true` = their earnings are paid as Zinn® credit, which can be spent on the
            platform and never withdrawn as cash.
        needs_new_method (bool): The seller has a destination we no longer pay to (`unsupported`, e.g. Payoneer) and
            nothing usable instead — the screen asks them to choose one of the three.
        data (list[MarketplacePayoutMethod]):
        rails (list[MarketplacePayoutRailOption]):
    """

    paid_as_credit: bool
    needs_new_method: bool
    data: list[MarketplacePayoutMethod]
    rails: list[MarketplacePayoutRailOption]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        paid_as_credit = self.paid_as_credit

        needs_new_method = self.needs_new_method

        data = []
        for data_item_data in self.data:
            data_item = data_item_data.to_dict()
            data.append(data_item)

        rails = []
        for rails_item_data in self.rails:
            rails_item = rails_item_data.to_dict()
            rails.append(rails_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "paid_as_credit": paid_as_credit,
                "needs_new_method": needs_new_method,
                "data": data,
                "rails": rails,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.marketplace_payout_method import MarketplacePayoutMethod  # noqa: PLC0415
        from ..models.marketplace_payout_rail_option import MarketplacePayoutRailOption  # noqa: PLC0415

        d = dict(src_dict)
        paid_as_credit = d.pop("paid_as_credit")

        needs_new_method = d.pop("needs_new_method")

        data = []
        _data = d.pop("data")
        for data_item_data in _data:
            data_item = MarketplacePayoutMethod.from_dict(data_item_data)

            data.append(data_item)

        rails = []
        _rails = d.pop("rails")
        for rails_item_data in _rails:
            rails_item = MarketplacePayoutRailOption.from_dict(rails_item_data)

            rails.append(rails_item)

        marketplace_payout_method_list = cls(
            paid_as_credit=paid_as_credit,
            needs_new_method=needs_new_method,
            data=data,
            rails=rails,
        )

        marketplace_payout_method_list.additional_properties = d
        return marketplace_payout_method_list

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
