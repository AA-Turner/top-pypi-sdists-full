from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

T = TypeVar("T", bound="SubscriptionAutoRenewRequest")


@_attrs_define
class SubscriptionAutoRenewRequest:
    """The renewal switch. `auto_renew` is **required** rather than defaulted: a missing field on a control that decides
    whether somebody is charged again must be a 422, never an assumed "on".

        Attributes:
            auto_renew (bool): `true` to charge the payment method automatically at `current_period_end`; `false` to keep
                the plan and be invoiced each period instead (nothing stored is charged).
    """

    auto_renew: bool

    def to_dict(self) -> dict[str, Any]:
        auto_renew = self.auto_renew

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "auto_renew": auto_renew,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        auto_renew = d.pop("auto_renew")

        subscription_auto_renew_request = cls(
            auto_renew=auto_renew,
        )

        return subscription_auto_renew_request
