from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_update_commission_plan import AffiliateUpdateCommissionPlan
from ..models.affiliate_update_payout_destination import AffiliateUpdatePayoutDestination
from ..types import UNSET, Unset

T = TypeVar("T", bound="AffiliateUpdate")


@_attrs_define
class AffiliateUpdate:
    """Send `commission_plan`, `payout_destination`, or both.

    Attributes:
        commission_plan (AffiliateUpdateCommissionPlan | Unset):
        payout_destination (AffiliateUpdatePayoutDestination | Unset):
    """

    commission_plan: AffiliateUpdateCommissionPlan | Unset = UNSET
    payout_destination: AffiliateUpdatePayoutDestination | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        commission_plan: str | Unset = UNSET
        if not isinstance(self.commission_plan, Unset):
            commission_plan = self.commission_plan.value

        payout_destination: str | Unset = UNSET
        if not isinstance(self.payout_destination, Unset):
            payout_destination = self.payout_destination.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if commission_plan is not UNSET:
            field_dict["commission_plan"] = commission_plan
        if payout_destination is not UNSET:
            field_dict["payout_destination"] = payout_destination

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        _commission_plan = d.pop("commission_plan", UNSET)
        commission_plan: AffiliateUpdateCommissionPlan | Unset
        if isinstance(_commission_plan, Unset):
            commission_plan = UNSET
        else:
            commission_plan = AffiliateUpdateCommissionPlan(_commission_plan)

        _payout_destination = d.pop("payout_destination", UNSET)
        payout_destination: AffiliateUpdatePayoutDestination | Unset
        if isinstance(_payout_destination, Unset):
            payout_destination = UNSET
        else:
            payout_destination = AffiliateUpdatePayoutDestination(_payout_destination)

        affiliate_update = cls(
            commission_plan=commission_plan,
            payout_destination=payout_destination,
        )

        affiliate_update.additional_properties = d
        return affiliate_update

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
