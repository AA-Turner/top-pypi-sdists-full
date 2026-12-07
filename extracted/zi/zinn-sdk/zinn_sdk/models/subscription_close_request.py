from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define

from ..models.cancellation_reason import CancellationReason
from ..types import UNSET, Unset

T = TypeVar("T", bound="SubscriptionCloseRequest")


@_attrs_define
class SubscriptionCloseRequest:
    """Close a plan now. `confirm` must be `true` unless `accept_free_month` is. The exit survey (`reasons`, at least one)
    is required.

        Attributes:
            reasons (list[CancellationReason]): One or more reasons; an empty list is refused (`REASONS_REQUIRED`).
            disliked (str | Unset):
            could_have_done (str | Unset):
            accept_free_month (bool | Unset):  Default: False.
            confirm (bool | Unset): Must be `true`; the sites on the plan go offline at once.
            claim_money_back (bool | Unset): Claim the 30-day money-back guarantee as Zinn® credit. Refused when the
                preview's `money_back.eligible` is false. Default: False.
    """

    reasons: list[CancellationReason]
    disliked: str | Unset = UNSET
    could_have_done: str | Unset = UNSET
    accept_free_month: bool | Unset = False
    confirm: bool | Unset = UNSET
    claim_money_back: bool | Unset = False

    def to_dict(self) -> dict[str, Any]:
        reasons = []
        for componentsschemas_cancellation_reason_list_item_data in self.reasons:
            componentsschemas_cancellation_reason_list_item = componentsschemas_cancellation_reason_list_item_data.value
            reasons.append(componentsschemas_cancellation_reason_list_item)

        disliked = self.disliked

        could_have_done = self.could_have_done

        accept_free_month = self.accept_free_month

        confirm = self.confirm

        claim_money_back = self.claim_money_back

        field_dict: dict[str, Any] = {}

        field_dict.update(
            {
                "reasons": reasons,
            }
        )
        if disliked is not UNSET:
            field_dict["disliked"] = disliked
        if could_have_done is not UNSET:
            field_dict["could_have_done"] = could_have_done
        if accept_free_month is not UNSET:
            field_dict["accept_free_month"] = accept_free_month
        if confirm is not UNSET:
            field_dict["confirm"] = confirm
        if claim_money_back is not UNSET:
            field_dict["claim_money_back"] = claim_money_back

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        reasons = []
        _reasons = d.pop("reasons")
        for componentsschemas_cancellation_reason_list_item_data in _reasons:
            componentsschemas_cancellation_reason_list_item = CancellationReason(
                componentsschemas_cancellation_reason_list_item_data
            )

            reasons.append(componentsschemas_cancellation_reason_list_item)

        disliked = d.pop("disliked", UNSET)

        could_have_done = d.pop("could_have_done", UNSET)

        accept_free_month = d.pop("accept_free_month", UNSET)

        confirm = d.pop("confirm", UNSET)

        claim_money_back = d.pop("claim_money_back", UNSET)

        subscription_close_request = cls(
            reasons=reasons,
            disliked=disliked,
            could_have_done=could_have_done,
            accept_free_month=accept_free_month,
            confirm=confirm,
            claim_money_back=claim_money_back,
        )

        return subscription_close_request
