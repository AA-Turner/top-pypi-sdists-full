from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_commission_settle_action import AffiliateCommissionSettleAction
from ..types import UNSET, Unset

T = TypeVar("T", bound="AffiliateCommissionSettle")


@_attrs_define
class AffiliateCommissionSettle:
    """
    Attributes:
        action (AffiliateCommissionSettleAction):
        payout_ref (str | Unset): Set on `pay` — the wallet credit or payout id the money moved through.
        reason (str | Unset): Set on `reverse`.
    """

    action: AffiliateCommissionSettleAction
    payout_ref: str | Unset = UNSET
    reason: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        action = self.action.value

        payout_ref = self.payout_ref

        reason = self.reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "action": action,
            }
        )
        if payout_ref is not UNSET:
            field_dict["payout_ref"] = payout_ref
        if reason is not UNSET:
            field_dict["reason"] = reason

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        action = AffiliateCommissionSettleAction(d.pop("action"))

        payout_ref = d.pop("payout_ref", UNSET)

        reason = d.pop("reason", UNSET)

        affiliate_commission_settle = cls(
            action=action,
            payout_ref=payout_ref,
            reason=reason,
        )

        affiliate_commission_settle.additional_properties = d
        return affiliate_commission_settle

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
