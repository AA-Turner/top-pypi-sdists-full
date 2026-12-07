from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cancellation_reason import CancellationReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="PartnerSubscriptionCancel")


@_attrs_define
class PartnerSubscriptionCancel:
    """
    Attributes:
        refund (bool | Unset): Must be `false` or absent. `true` is refused with `refund_not_offered` and nothing is
            changed — this route never moves money. Default: False.
        reasons (list[CancellationReason] | Unset): Optional exit survey (DAY-0928): why the customer cancels. Recorded
            when given; omitting it changes nothing (existing WHMCS/HostBill modules send none).
        disliked (str | Unset):
        could_have_done (str | Unset):
    """

    refund: bool | Unset = False
    reasons: list[CancellationReason] | Unset = UNSET
    disliked: str | Unset = UNSET
    could_have_done: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        refund = self.refund

        reasons: list[str] | Unset = UNSET
        if not isinstance(self.reasons, Unset):
            reasons = []
            for reasons_item_data in self.reasons:
                reasons_item = reasons_item_data.value
                reasons.append(reasons_item)

        disliked = self.disliked

        could_have_done = self.could_have_done

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if refund is not UNSET:
            field_dict["refund"] = refund
        if reasons is not UNSET:
            field_dict["reasons"] = reasons
        if disliked is not UNSET:
            field_dict["disliked"] = disliked
        if could_have_done is not UNSET:
            field_dict["could_have_done"] = could_have_done

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        refund = d.pop("refund", UNSET)

        _reasons = d.pop("reasons", UNSET)
        reasons: list[CancellationReason] | Unset = UNSET
        if _reasons is not UNSET:
            reasons = []
            for reasons_item_data in _reasons:
                reasons_item = CancellationReason(reasons_item_data)

                reasons.append(reasons_item)

        disliked = d.pop("disliked", UNSET)

        could_have_done = d.pop("could_have_done", UNSET)

        partner_subscription_cancel = cls(
            refund=refund,
            reasons=reasons,
            disliked=disliked,
            could_have_done=could_have_done,
        )

        partner_subscription_cancel.additional_properties = d
        return partner_subscription_cancel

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
