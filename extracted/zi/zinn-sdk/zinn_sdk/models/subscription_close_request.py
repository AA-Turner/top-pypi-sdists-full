from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..types import UNSET, Unset

T = TypeVar("T", bound="SubscriptionCloseRequest")


@_attrs_define
class SubscriptionCloseRequest:
    """Close a plan now. `confirm` must be `true`.

    Attributes:
        confirm (bool): Must be `true`; the sites on the plan go offline at once.
        claim_money_back (bool | Unset): Claim the 30-day money-back guarantee as Zinn® credit. Refused when the
            preview's `money_back.eligible` is false. Default: False.
    """

    confirm: bool
    claim_money_back: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        confirm = self.confirm

        claim_money_back = self.claim_money_back

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "confirm": confirm,
            }
        )
        if claim_money_back is not UNSET:
            field_dict["claim_money_back"] = claim_money_back

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        confirm = d.pop("confirm")

        claim_money_back = d.pop("claim_money_back", UNSET)

        subscription_close_request = cls(
            confirm=confirm,
            claim_money_back=claim_money_back,
        )

        return subscription_close_request
