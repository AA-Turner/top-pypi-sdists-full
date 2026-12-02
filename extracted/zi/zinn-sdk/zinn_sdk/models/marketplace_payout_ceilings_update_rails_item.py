from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_payout_ceilings_update_rails_item_payout_mode import (
    MarketplacePayoutCeilingsUpdateRailsItemPayoutMode,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePayoutCeilingsUpdateRailsItem")


@_attrs_define
class MarketplacePayoutCeilingsUpdateRailsItem:
    """
    Attributes:
        code (str):
        payout_mode (MarketplacePayoutCeilingsUpdateRailsItemPayoutMode | Unset):
        fee_bps (int | Unset):
        fee_cap_domestic_minor (int | Unset):
        fee_cap_international_minor (int | Unset):
    """

    code: str
    payout_mode: MarketplacePayoutCeilingsUpdateRailsItemPayoutMode | Unset = UNSET
    fee_bps: int | Unset = UNSET
    fee_cap_domestic_minor: int | Unset = UNSET
    fee_cap_international_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        payout_mode: str | Unset = UNSET
        if not isinstance(self.payout_mode, Unset):
            payout_mode = self.payout_mode.value

        fee_bps = self.fee_bps

        fee_cap_domestic_minor = self.fee_cap_domestic_minor

        fee_cap_international_minor = self.fee_cap_international_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
            }
        )
        if payout_mode is not UNSET:
            field_dict["payout_mode"] = payout_mode
        if fee_bps is not UNSET:
            field_dict["fee_bps"] = fee_bps
        if fee_cap_domestic_minor is not UNSET:
            field_dict["fee_cap_domestic_minor"] = fee_cap_domestic_minor
        if fee_cap_international_minor is not UNSET:
            field_dict["fee_cap_international_minor"] = fee_cap_international_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        code = d.pop("code")

        _payout_mode = d.pop("payout_mode", UNSET)
        payout_mode: MarketplacePayoutCeilingsUpdateRailsItemPayoutMode | Unset
        if isinstance(_payout_mode, Unset):
            payout_mode = UNSET
        else:
            payout_mode = MarketplacePayoutCeilingsUpdateRailsItemPayoutMode(_payout_mode)

        fee_bps = d.pop("fee_bps", UNSET)

        fee_cap_domestic_minor = d.pop("fee_cap_domestic_minor", UNSET)

        fee_cap_international_minor = d.pop("fee_cap_international_minor", UNSET)

        marketplace_payout_ceilings_update_rails_item = cls(
            code=code,
            payout_mode=payout_mode,
            fee_bps=fee_bps,
            fee_cap_domestic_minor=fee_cap_domestic_minor,
            fee_cap_international_minor=fee_cap_international_minor,
        )

        marketplace_payout_ceilings_update_rails_item.additional_properties = d
        return marketplace_payout_ceilings_update_rails_item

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
