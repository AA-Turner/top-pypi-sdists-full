from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.set_affiliate_payout_method_body_rail import SetAffiliatePayoutMethodBodyRail
from ..types import UNSET, Unset

T = TypeVar("T", bound="SetAffiliatePayoutMethodBody")


@_attrs_define
class SetAffiliatePayoutMethodBody:
    """
    Attributes:
        rail (SetAffiliatePayoutMethodBodyRail):
        org_id (UUID | Unset):
        paypal_email (str | Unset):
        crypto_email (str | Unset): The e-mail the crypto payout is claimed at (rail `crypto`).
        account_holder_name (str | Unset):
        bank_account (str | Unset): IBAN or account number.
        bank_code (str | Unset): Sort code, routing number or BIC.
        country (str | Unset):
        currency (str | Unset):
    """

    rail: SetAffiliatePayoutMethodBodyRail
    org_id: UUID | Unset = UNSET
    paypal_email: str | Unset = UNSET
    crypto_email: str | Unset = UNSET
    account_holder_name: str | Unset = UNSET
    bank_account: str | Unset = UNSET
    bank_code: str | Unset = UNSET
    country: str | Unset = UNSET
    currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        rail = self.rail.value

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        paypal_email = self.paypal_email

        crypto_email = self.crypto_email

        account_holder_name = self.account_holder_name

        bank_account = self.bank_account

        bank_code = self.bank_code

        country = self.country

        currency = self.currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "rail": rail,
            }
        )
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if paypal_email is not UNSET:
            field_dict["paypal_email"] = paypal_email
        if crypto_email is not UNSET:
            field_dict["crypto_email"] = crypto_email
        if account_holder_name is not UNSET:
            field_dict["account_holder_name"] = account_holder_name
        if bank_account is not UNSET:
            field_dict["bank_account"] = bank_account
        if bank_code is not UNSET:
            field_dict["bank_code"] = bank_code
        if country is not UNSET:
            field_dict["country"] = country
        if currency is not UNSET:
            field_dict["currency"] = currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        rail = SetAffiliatePayoutMethodBodyRail(d.pop("rail"))

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        paypal_email = d.pop("paypal_email", UNSET)

        crypto_email = d.pop("crypto_email", UNSET)

        account_holder_name = d.pop("account_holder_name", UNSET)

        bank_account = d.pop("bank_account", UNSET)

        bank_code = d.pop("bank_code", UNSET)

        country = d.pop("country", UNSET)

        currency = d.pop("currency", UNSET)

        set_affiliate_payout_method_body = cls(
            rail=rail,
            org_id=org_id,
            paypal_email=paypal_email,
            crypto_email=crypto_email,
            account_holder_name=account_holder_name,
            bank_account=bank_account,
            bank_code=bank_code,
            country=country,
            currency=currency,
        )

        set_affiliate_payout_method_body.additional_properties = d
        return set_affiliate_payout_method_body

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
