from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.error_detail_choices_item import ErrorDetailChoicesItem


T = TypeVar("T", bound="ErrorDetail")


@_attrs_define
class ErrorDetail:
    """
    Attributes:
        field (str): JSON path to the offending field. Example: default_currency.
        code (str):  Example: INVALID.
        message (str | Unset):  Example: Must be a supported ISO 4217 currency code..
        fresh_total_minor (int | Unset): Only on a `TOTAL_CHANGED` refusal from `POST /v1/public/checkout` (docs/1311):
            the order total (tax included, minor units) the checkout WILL place or resume at. A resumed order is frozen, so
            after a billing-country or price change the basket's re-quote never equals it; the page shows this figure and
            sends it back as `expected_total_minor` on the next press. Equality is still required: a stale, lower or higher
            figure is refused again and never paid. Example: 960.
        provider (str | Unset): Only on an `EMAIL_MAILBOX_FULL` detail from `POST /v1/public/checkout` (MAILQUOTA): the
            mailbox provider whose inbox is full ("Gmail", "Outlook"), or empty when unknown. Example: Gmail.
        suggestion (str | Unset): Only on an `EMAIL_POSSIBLE_TYPO` detail of a `403 SIGNUP_EMAIL_REFUSED` (EMAILTYPO):
            the address as typed with its domain replaced by the one the e-mail validator suggested. A page may put it in
            the e-mail field for the buyer to confirm. Example: ann@gmail.com.
        checkout_url (str | Unset): Only on a `NOT_RENEWABLE` detail from `POST
            /v1/subscriptions/{subscriptionId}/renew-now` for a trial with no paid plan (ONEPAY-A2): the dashboard-relative
            checkout for the trialled plan (`/checkout?plan=<code>&line=<line>`). Example:
            /checkout?plan=starter&line=mainstream.
        credit_id (str | Unset): Only on a `later_credit_found` detail of a 422 from the staff-only `POST
            /v1/admin/orphan-debits/{debitId}/resolve`: the later credit found (`<ledger>:<id>`, ledger `account_credit` or
            `client_float`).
        credit_at (datetime.datetime | Unset): Only beside `credit_id`: when that credit was given.
        amount_minor (str | Unset): Only on an `included_domain_locked` or `free_transfer_locked` detail of a site
            transfer preview or refusal (P1-102, P6d-035): the free domain's release price in minor units, as a decimal
            string. The sender may pay it from Zinn® credit to release the domain before `until`. Example: 1299.
        currency (str | Unset): Only beside `amount_minor`, the ISO 4217 code of the release price. Example: USD.
        until (datetime.date | Unset): Only on an `included_domain_locked` or `free_transfer_locked` detail: the date
            (UTC) the free domain's (or free transfer's) stay term ends; after it the domain moves free. Example:
            2027-11-24.
        domain_id (str | Unset): Only on an `included_domain_locked` or `free_transfer_locked` detail: the id of the
            domain registration, so a client can link to the domain page where the release price is paid.
        choices (list[ErrorDetailChoicesItem] | Unset): Only on a `PACKAGE_CHOICE_REQUIRED` or `PACKAGE_NOT_AVAILABLE`
            detail of `restoreDeletedSite` (PLANREBIND): the live plans of this organization, on the site's product line,
            with a free site slot, that the site could go back on. Send one as `subscription_id`.
    """

    field: str
    code: str
    message: str | Unset = UNSET
    fresh_total_minor: int | Unset = UNSET
    provider: str | Unset = UNSET
    suggestion: str | Unset = UNSET
    checkout_url: str | Unset = UNSET
    credit_id: str | Unset = UNSET
    credit_at: datetime.datetime | Unset = UNSET
    amount_minor: str | Unset = UNSET
    currency: str | Unset = UNSET
    until: datetime.date | Unset = UNSET
    domain_id: str | Unset = UNSET
    choices: list[ErrorDetailChoicesItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        field = self.field

        code = self.code

        message = self.message

        fresh_total_minor = self.fresh_total_minor

        provider = self.provider

        suggestion = self.suggestion

        checkout_url = self.checkout_url

        credit_id = self.credit_id

        credit_at: str | Unset = UNSET
        if not isinstance(self.credit_at, Unset):
            credit_at = self.credit_at.isoformat()

        amount_minor = self.amount_minor

        currency = self.currency

        until: str | Unset = UNSET
        if not isinstance(self.until, Unset):
            until = self.until.isoformat()

        domain_id = self.domain_id

        choices: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.choices, Unset):
            choices = []
            for choices_item_data in self.choices:
                choices_item = choices_item_data.to_dict()
                choices.append(choices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "field": field,
                "code": code,
            }
        )
        if message is not UNSET:
            field_dict["message"] = message
        if fresh_total_minor is not UNSET:
            field_dict["fresh_total_minor"] = fresh_total_minor
        if provider is not UNSET:
            field_dict["provider"] = provider
        if suggestion is not UNSET:
            field_dict["suggestion"] = suggestion
        if checkout_url is not UNSET:
            field_dict["checkout_url"] = checkout_url
        if credit_id is not UNSET:
            field_dict["credit_id"] = credit_id
        if credit_at is not UNSET:
            field_dict["credit_at"] = credit_at
        if amount_minor is not UNSET:
            field_dict["amount_minor"] = amount_minor
        if currency is not UNSET:
            field_dict["currency"] = currency
        if until is not UNSET:
            field_dict["until"] = until
        if domain_id is not UNSET:
            field_dict["domain_id"] = domain_id
        if choices is not UNSET:
            field_dict["choices"] = choices

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.error_detail_choices_item import ErrorDetailChoicesItem  # noqa: PLC0415

        d = dict(src_dict)
        field = d.pop("field")

        code = d.pop("code")

        message = d.pop("message", UNSET)

        fresh_total_minor = d.pop("fresh_total_minor", UNSET)

        provider = d.pop("provider", UNSET)

        suggestion = d.pop("suggestion", UNSET)

        checkout_url = d.pop("checkout_url", UNSET)

        credit_id = d.pop("credit_id", UNSET)

        _credit_at = d.pop("credit_at", UNSET)
        credit_at: datetime.datetime | Unset
        if isinstance(_credit_at, Unset):
            credit_at = UNSET
        else:
            credit_at = datetime.datetime.fromisoformat(_credit_at)

        amount_minor = d.pop("amount_minor", UNSET)

        currency = d.pop("currency", UNSET)

        _until = d.pop("until", UNSET)
        until: datetime.date | Unset
        if isinstance(_until, Unset):
            until = UNSET
        else:
            until = datetime.date.fromisoformat(_until)

        domain_id = d.pop("domain_id", UNSET)

        _choices = d.pop("choices", UNSET)
        choices: list[ErrorDetailChoicesItem] | Unset = UNSET
        if _choices is not UNSET:
            choices = []
            for choices_item_data in _choices:
                choices_item = ErrorDetailChoicesItem.from_dict(choices_item_data)

                choices.append(choices_item)

        error_detail = cls(
            field=field,
            code=code,
            message=message,
            fresh_total_minor=fresh_total_minor,
            provider=provider,
            suggestion=suggestion,
            checkout_url=checkout_url,
            credit_id=credit_id,
            credit_at=credit_at,
            amount_minor=amount_minor,
            currency=currency,
            until=until,
            domain_id=domain_id,
            choices=choices,
        )

        error_detail.additional_properties = d
        return error_detail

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
