from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.affiliate_sales_page_sales_item_taken_back_reason import AffiliateSalesPageSalesItemTakenBackReason

if TYPE_CHECKING:
    from ..models.affiliate_sales_page_sales_item_click_ids import AffiliateSalesPageSalesItemClickIds


T = TypeVar("T", bound="AffiliateSalesPageSalesItem")


@_attrs_define
class AffiliateSalesPageSalesItem:
    """
    Attributes:
        sale_id (UUID):
        referral_id (UUID):
        earned_at (datetime.datetime):
        state (str):
        taken_back_reason (AffiliateSalesPageSalesItemTakenBackReason): Why the commission was taken back because the
            customer's money went back, or empty.
        amount_minor (int): Commission in minor units (negative = clawback).
        currency (str):
        basis_minor (int): The net the commission was earned on.
        rate_bps (int):
        sub (str): The campaign link's sub-id, or empty.
        click_ids (AffiliateSalesPageSalesItemClickIds):
    """

    sale_id: UUID
    referral_id: UUID
    earned_at: datetime.datetime
    state: str
    taken_back_reason: AffiliateSalesPageSalesItemTakenBackReason
    amount_minor: int
    currency: str
    basis_minor: int
    rate_bps: int
    sub: str
    click_ids: AffiliateSalesPageSalesItemClickIds
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sale_id = str(self.sale_id)

        referral_id = str(self.referral_id)

        earned_at = self.earned_at.isoformat()

        state = self.state

        taken_back_reason = self.taken_back_reason.value

        amount_minor = self.amount_minor

        currency = self.currency

        basis_minor = self.basis_minor

        rate_bps = self.rate_bps

        sub = self.sub

        click_ids = self.click_ids.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sale_id": sale_id,
                "referral_id": referral_id,
                "earned_at": earned_at,
                "state": state,
                "taken_back_reason": taken_back_reason,
                "amount_minor": amount_minor,
                "currency": currency,
                "basis_minor": basis_minor,
                "rate_bps": rate_bps,
                "sub": sub,
                "click_ids": click_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.affiliate_sales_page_sales_item_click_ids import AffiliateSalesPageSalesItemClickIds  # noqa: PLC0415

        d = dict(src_dict)
        sale_id = UUID(d.pop("sale_id"))

        referral_id = UUID(d.pop("referral_id"))

        earned_at = datetime.datetime.fromisoformat(d.pop("earned_at"))

        state = d.pop("state")

        taken_back_reason = AffiliateSalesPageSalesItemTakenBackReason(d.pop("taken_back_reason"))

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        basis_minor = d.pop("basis_minor")

        rate_bps = d.pop("rate_bps")

        sub = d.pop("sub")

        click_ids = AffiliateSalesPageSalesItemClickIds.from_dict(d.pop("click_ids"))

        affiliate_sales_page_sales_item = cls(
            sale_id=sale_id,
            referral_id=referral_id,
            earned_at=earned_at,
            state=state,
            taken_back_reason=taken_back_reason,
            amount_minor=amount_minor,
            currency=currency,
            basis_minor=basis_minor,
            rate_bps=rate_bps,
            sub=sub,
            click_ids=click_ids,
        )

        affiliate_sales_page_sales_item.additional_properties = d
        return affiliate_sales_page_sales_item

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
