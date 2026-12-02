from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_join_commission_plan import AffiliateJoinCommissionPlan
from ..models.affiliate_join_payout_destination import AffiliateJoinPayoutDestination

T = TypeVar("T", bound="AffiliateJoin")


@_attrs_define
class AffiliateJoin:
    """
    Attributes:
        commission_plan (AffiliateJoinCommissionPlan):
        payout_destination (AffiliateJoinPayoutDestination):
        accept_terms (bool): Must be `true`. An affiliate agreement is a contract about money, so acceptance is recorded
            explicitly rather than assumed.
    """

    commission_plan: AffiliateJoinCommissionPlan
    payout_destination: AffiliateJoinPayoutDestination
    accept_terms: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        commission_plan = self.commission_plan.value

        payout_destination = self.payout_destination.value

        accept_terms = self.accept_terms

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "commission_plan": commission_plan,
                "payout_destination": payout_destination,
                "accept_terms": accept_terms,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        commission_plan = AffiliateJoinCommissionPlan(d.pop("commission_plan"))

        payout_destination = AffiliateJoinPayoutDestination(d.pop("payout_destination"))

        accept_terms = d.pop("accept_terms")

        affiliate_join = cls(
            commission_plan=commission_plan,
            payout_destination=payout_destination,
            accept_terms=accept_terms,
        )

        affiliate_join.additional_properties = d
        return affiliate_join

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
