from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplaceRefundCreditDryRunItem")


@_attrs_define
class MarketplaceRefundCreditDryRunItem:
    """
    Attributes:
        sale_id (UUID):
        buyer_org_id (UUID):
        credit_minor (int):
        credit_currency (str):
        refusal (str):
        vendor_org_id (UUID | Unset):
        listing_title (str | Unset):
        invoice_id (str | Unset):
        invoice_number (str | Unset):
        payable_minor (int | Unset):
        payable_state (str | Unset):
        fx_difference_minor (int | Unset):
        refusal_message (str | Unset):
    """

    sale_id: UUID
    buyer_org_id: UUID
    credit_minor: int
    credit_currency: str
    refusal: str
    vendor_org_id: UUID | Unset = UNSET
    listing_title: str | Unset = UNSET
    invoice_id: str | Unset = UNSET
    invoice_number: str | Unset = UNSET
    payable_minor: int | Unset = UNSET
    payable_state: str | Unset = UNSET
    fx_difference_minor: int | Unset = UNSET
    refusal_message: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        sale_id = str(self.sale_id)

        buyer_org_id = str(self.buyer_org_id)

        credit_minor = self.credit_minor

        credit_currency = self.credit_currency

        refusal = self.refusal

        vendor_org_id: str | Unset = UNSET
        if not isinstance(self.vendor_org_id, Unset):
            vendor_org_id = str(self.vendor_org_id)

        listing_title = self.listing_title

        invoice_id = self.invoice_id

        invoice_number = self.invoice_number

        payable_minor = self.payable_minor

        payable_state = self.payable_state

        fx_difference_minor = self.fx_difference_minor

        refusal_message = self.refusal_message

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "sale_id": sale_id,
                "buyer_org_id": buyer_org_id,
                "credit_minor": credit_minor,
                "credit_currency": credit_currency,
                "refusal": refusal,
            }
        )
        if vendor_org_id is not UNSET:
            field_dict["vendor_org_id"] = vendor_org_id
        if listing_title is not UNSET:
            field_dict["listing_title"] = listing_title
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id
        if invoice_number is not UNSET:
            field_dict["invoice_number"] = invoice_number
        if payable_minor is not UNSET:
            field_dict["payable_minor"] = payable_minor
        if payable_state is not UNSET:
            field_dict["payable_state"] = payable_state
        if fx_difference_minor is not UNSET:
            field_dict["fx_difference_minor"] = fx_difference_minor
        if refusal_message is not UNSET:
            field_dict["refusal_message"] = refusal_message

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        sale_id = UUID(d.pop("sale_id"))

        buyer_org_id = UUID(d.pop("buyer_org_id"))

        credit_minor = d.pop("credit_minor")

        credit_currency = d.pop("credit_currency")

        refusal = d.pop("refusal")

        _vendor_org_id = d.pop("vendor_org_id", UNSET)
        vendor_org_id: UUID | Unset
        if isinstance(_vendor_org_id, Unset):
            vendor_org_id = UNSET
        else:
            vendor_org_id = UUID(_vendor_org_id)

        listing_title = d.pop("listing_title", UNSET)

        invoice_id = d.pop("invoice_id", UNSET)

        invoice_number = d.pop("invoice_number", UNSET)

        payable_minor = d.pop("payable_minor", UNSET)

        payable_state = d.pop("payable_state", UNSET)

        fx_difference_minor = d.pop("fx_difference_minor", UNSET)

        refusal_message = d.pop("refusal_message", UNSET)

        marketplace_refund_credit_dry_run_item = cls(
            sale_id=sale_id,
            buyer_org_id=buyer_org_id,
            credit_minor=credit_minor,
            credit_currency=credit_currency,
            refusal=refusal,
            vendor_org_id=vendor_org_id,
            listing_title=listing_title,
            invoice_id=invoice_id,
            invoice_number=invoice_number,
            payable_minor=payable_minor,
            payable_state=payable_state,
            fx_difference_minor=fx_difference_minor,
            refusal_message=refusal_message,
        )

        marketplace_refund_credit_dry_run_item.additional_properties = d
        return marketplace_refund_credit_dry_run_item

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
