from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.publisher_application_input_currency import PublisherApplicationInputCurrency
from ..models.publisher_application_input_payout_method import PublisherApplicationInputPayoutMethod
from ..types import UNSET, Unset

T = TypeVar("T", bound="PublisherApplicationInput")


@_attrs_define
class PublisherApplicationInput:
    """
    Attributes:
        domain (str):
        price_minor (int): What the publisher wants for one post, integer minor units.
        currency (PublisherApplicationInputCurrency):
        contact_email (str):
        payout_method (PublisherApplicationInputPayoutMethod):
        accept_terms (bool):
        turnaround_days (int | Unset):  Default: 7.
        dofollow (bool | Unset):  Default: True.
        payout_email (str | Unset): The PayPal address; required when payout_method is paypal.
    """

    domain: str
    price_minor: int
    currency: PublisherApplicationInputCurrency
    contact_email: str
    payout_method: PublisherApplicationInputPayoutMethod
    accept_terms: bool
    turnaround_days: int | Unset = 7
    dofollow: bool | Unset = True
    payout_email: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        domain = self.domain

        price_minor = self.price_minor

        currency = self.currency.value

        contact_email = self.contact_email

        payout_method = self.payout_method.value

        accept_terms = self.accept_terms

        turnaround_days = self.turnaround_days

        dofollow = self.dofollow

        payout_email = self.payout_email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "domain": domain,
                "price_minor": price_minor,
                "currency": currency,
                "contact_email": contact_email,
                "payout_method": payout_method,
                "accept_terms": accept_terms,
            }
        )
        if turnaround_days is not UNSET:
            field_dict["turnaround_days"] = turnaround_days
        if dofollow is not UNSET:
            field_dict["dofollow"] = dofollow
        if payout_email is not UNSET:
            field_dict["payout_email"] = payout_email

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        domain = d.pop("domain")

        price_minor = d.pop("price_minor")

        currency = PublisherApplicationInputCurrency(d.pop("currency"))

        contact_email = d.pop("contact_email")

        payout_method = PublisherApplicationInputPayoutMethod(d.pop("payout_method"))

        accept_terms = d.pop("accept_terms")

        turnaround_days = d.pop("turnaround_days", UNSET)

        dofollow = d.pop("dofollow", UNSET)

        payout_email = d.pop("payout_email", UNSET)

        publisher_application_input = cls(
            domain=domain,
            price_minor=price_minor,
            currency=currency,
            contact_email=contact_email,
            payout_method=payout_method,
            accept_terms=accept_terms,
            turnaround_days=turnaround_days,
            dofollow=dofollow,
            payout_email=payout_email,
        )

        publisher_application_input.additional_properties = d
        return publisher_application_input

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
