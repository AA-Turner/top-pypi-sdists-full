from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.agency_invoice_checkout_action_kind import AgencyInvoiceCheckoutActionKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="AgencyInvoiceCheckout")


@_attrs_define
class AgencyInvoiceCheckout:
    """
    Attributes:
        status (str): `captured` when the rail settled synchronously, `pending` for a crypto invoice or an unconfirmed
            intent, `requires_action` for 3-D Secure.
        amount_minor (int):
        currency (str):
        provider_code (str | Unset):
        client_token (None | str | Unset): A short-lived client-side credential for the gateway's browser SDK. ⛔ Never
            persisted anywhere.
        redirect_url (None | str | Unset): Where to send the payer for rails that use an approval or hosted page.
        action_kind (AgencyInvoiceCheckoutActionKind | Unset): `card_form`: mount the gateway's card form with
            `client_token` and `publishable_key`; the agency's signed webhook settles the invoice.
        publishable_key (str | Unset): With `action_kind: card_form`, the AGENCY's own Stripe publishable key (public by
            design). The platform's own key cannot confirm an intent on the agency's account.
    """

    status: str
    amount_minor: int
    currency: str
    provider_code: str | Unset = UNSET
    client_token: None | str | Unset = UNSET
    redirect_url: None | str | Unset = UNSET
    action_kind: AgencyInvoiceCheckoutActionKind | Unset = UNSET
    publishable_key: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status

        amount_minor = self.amount_minor

        currency = self.currency

        provider_code = self.provider_code

        client_token: None | str | Unset
        if isinstance(self.client_token, Unset):
            client_token = UNSET
        else:
            client_token = self.client_token

        redirect_url: None | str | Unset
        if isinstance(self.redirect_url, Unset):
            redirect_url = UNSET
        else:
            redirect_url = self.redirect_url

        action_kind: str | Unset = UNSET
        if not isinstance(self.action_kind, Unset):
            action_kind = self.action_kind.value

        publishable_key = self.publishable_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "amount_minor": amount_minor,
                "currency": currency,
            }
        )
        if provider_code is not UNSET:
            field_dict["provider_code"] = provider_code
        if client_token is not UNSET:
            field_dict["client_token"] = client_token
        if redirect_url is not UNSET:
            field_dict["redirect_url"] = redirect_url
        if action_kind is not UNSET:
            field_dict["action_kind"] = action_kind
        if publishable_key is not UNSET:
            field_dict["publishable_key"] = publishable_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = d.pop("status")

        amount_minor = d.pop("amount_minor")

        currency = d.pop("currency")

        provider_code = d.pop("provider_code", UNSET)

        def _parse_client_token(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        client_token = _parse_client_token(d.pop("client_token", UNSET))

        def _parse_redirect_url(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        redirect_url = _parse_redirect_url(d.pop("redirect_url", UNSET))

        _action_kind = d.pop("action_kind", UNSET)
        action_kind: AgencyInvoiceCheckoutActionKind | Unset
        if isinstance(_action_kind, Unset):
            action_kind = UNSET
        else:
            action_kind = AgencyInvoiceCheckoutActionKind(_action_kind)

        publishable_key = d.pop("publishable_key", UNSET)

        agency_invoice_checkout = cls(
            status=status,
            amount_minor=amount_minor,
            currency=currency,
            provider_code=provider_code,
            client_token=client_token,
            redirect_url=redirect_url,
            action_kind=action_kind,
            publishable_key=publishable_key,
        )

        agency_invoice_checkout.additional_properties = d
        return agency_invoice_checkout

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
