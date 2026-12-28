from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.affiliate_money import AffiliateMoney


T = TypeVar("T", bound="AffiliateBalancesCurrenciesItem")


@_attrs_define
class AffiliateBalancesCurrenciesItem:
    """
    Attributes:
        currency (str):
        pending (AffiliateMoney): An amount in integer minor units plus its ISO currency (— money is never a float, and
            never a pre-formatted string the caller cannot sum or re-localise).
        approved (AffiliateMoney): An amount in integer minor units plus its ISO currency (— money is never a float, and
            never a pre-formatted string the caller cannot sum or re-localise).
        payable (AffiliateMoney): An amount in integer minor units plus its ISO currency (— money is never a float, and
            never a pre-formatted string the caller cannot sum or re-localise).
        queued (AffiliateMoney): An amount in integer minor units plus its ISO currency (— money is never a float, and
            never a pre-formatted string the caller cannot sum or re-localise).
        paid (AffiliateMoney): An amount in integer minor units plus its ISO currency (— money is never a float, and
            never a pre-formatted string the caller cannot sum or re-localise).
        clawed_back (AffiliateMoney): An amount in integer minor units plus its ISO currency (— money is never a float,
            and never a pre-formatted string the caller cannot sum or re-localise).
        minimum_payout (AffiliateMoney): An amount in integer minor units plus its ISO currency (— money is never a
            float, and never a pre-formatted string the caller cannot sum or re-localise).
        hold_reason (None | str): Why an approved amount is not payable yet, or null. One of account_inactive,
            identity_required, identity_in_review, identity_rejected, payout_method_missing, payout_method_unconfirmed,
            payout_method_on_hold, below_minimum.
    """

    currency: str
    pending: AffiliateMoney
    approved: AffiliateMoney
    payable: AffiliateMoney
    queued: AffiliateMoney
    paid: AffiliateMoney
    clawed_back: AffiliateMoney
    minimum_payout: AffiliateMoney
    hold_reason: None | str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        pending = self.pending.to_dict()

        approved = self.approved.to_dict()

        payable = self.payable.to_dict()

        queued = self.queued.to_dict()

        paid = self.paid.to_dict()

        clawed_back = self.clawed_back.to_dict()

        minimum_payout = self.minimum_payout.to_dict()

        hold_reason: None | str
        hold_reason = self.hold_reason

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "pending": pending,
                "approved": approved,
                "payable": payable,
                "queued": queued,
                "paid": paid,
                "clawed_back": clawed_back,
                "minimum_payout": minimum_payout,
                "hold_reason": hold_reason,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_money import AffiliateMoney  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        pending = AffiliateMoney.from_dict(d.pop("pending"))

        approved = AffiliateMoney.from_dict(d.pop("approved"))

        payable = AffiliateMoney.from_dict(d.pop("payable"))

        queued = AffiliateMoney.from_dict(d.pop("queued"))

        paid = AffiliateMoney.from_dict(d.pop("paid"))

        clawed_back = AffiliateMoney.from_dict(d.pop("clawed_back"))

        minimum_payout = AffiliateMoney.from_dict(d.pop("minimum_payout"))

        def _parse_hold_reason(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        hold_reason = _parse_hold_reason(d.pop("hold_reason"))

        affiliate_balances_currencies_item = cls(
            currency=currency,
            pending=pending,
            approved=approved,
            payable=payable,
            queued=queued,
            paid=paid,
            clawed_back=clawed_back,
            minimum_payout=minimum_payout,
            hold_reason=hold_reason,
        )

        affiliate_balances_currencies_item.additional_properties = d
        return affiliate_balances_currencies_item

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
