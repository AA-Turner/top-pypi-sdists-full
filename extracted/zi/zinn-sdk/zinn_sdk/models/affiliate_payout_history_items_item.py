from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_payout_history_items_item_kind import AffiliatePayoutHistoryItemsItemKind
from ..models.affiliate_payout_history_items_item_state import AffiliatePayoutHistoryItemsItemState

if TYPE_CHECKING:
    from ..models.affiliate_money import AffiliateMoney


T = TypeVar("T", bound="AffiliatePayoutHistoryItemsItem")


@_attrs_define
class AffiliatePayoutHistoryItemsItem:
    """
    Attributes:
        kind (AffiliatePayoutHistoryItemsItemKind):
        state (AffiliatePayoutHistoryItemsItemState):
        amount (AffiliateMoney): An amount in integer minor units plus its ISO currency (— money is never a float, and
            never a pre-formatted string the caller cannot sum or re-localise).
        at (datetime.datetime):
        reference (str): The payment's reference, empty until it is sent.
        entries (int): How many commission entries it pays.
    """

    kind: AffiliatePayoutHistoryItemsItemKind
    state: AffiliatePayoutHistoryItemsItemState
    amount: AffiliateMoney
    at: datetime.datetime
    reference: str
    entries: int
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        state = self.state.value

        amount = self.amount.to_dict()

        at = self.at.isoformat()

        reference = self.reference

        entries = self.entries

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "state": state,
                "amount": amount,
                "at": at,
                "reference": reference,
                "entries": entries,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_money import AffiliateMoney  # noqa: PLC0415

        d = dict(src_dict)
        kind = AffiliatePayoutHistoryItemsItemKind(d.pop("kind"))

        state = AffiliatePayoutHistoryItemsItemState(d.pop("state"))

        amount = AffiliateMoney.from_dict(d.pop("amount"))

        at = datetime.datetime.fromisoformat(d.pop("at"))

        reference = d.pop("reference")

        entries = d.pop("entries")

        affiliate_payout_history_items_item = cls(
            kind=kind,
            state=state,
            amount=amount,
            at=at,
            reference=reference,
            entries=entries,
        )

        affiliate_payout_history_items_item.additional_properties = d
        return affiliate_payout_history_items_item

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
