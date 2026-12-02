from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.payment_config_provider import PaymentConfigProvider


T = TypeVar("T", bound="PaymentConfig")


@_attrs_define
class PaymentConfig:
    """What a browser needs to render a payment step. Public by construction — a *publishable* key plus which gateways are
    on.

        Attributes:
            providers (list[PaymentConfigProvider]):
            stripe_publishable_key (str): Empty when Stripe is not configured. Served here rather than baked into the SPA
                bundle so the merchant account can be rotated from admin (§2.35). Example: pk_test_51H….
            card_capture_available (bool): Whether the dashboard can show a card form. Computed here so "can this customer
                add a payment method?" has one answer rather than one per client.
            paypal_client_id (str): PayPal's client id, which goes in the JS SDK's script URL — the browser cannot render
                Buttons or hosted card fields without it. Public by construction (the catalogue marks it `secret: false`), and
                empty when PayPal is not configured. Example: AY….
            paypal_available (bool): Whether PayPal can actually be offered. Its own flag rather than something the SPA
                infers from `providers`: a PayPal row can be enabled with the client id blank, and a client reasoning "PayPal is
                listed, render the buttons" would mount an SDK with no client id and show the customer a broken payment option.
    """

    providers: list[PaymentConfigProvider]
    stripe_publishable_key: str
    card_capture_available: bool
    paypal_client_id: str
    paypal_available: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        providers = []
        for providers_item_data in self.providers:
            providers_item = providers_item_data.to_dict()
            providers.append(providers_item)

        stripe_publishable_key = self.stripe_publishable_key

        card_capture_available = self.card_capture_available

        paypal_client_id = self.paypal_client_id

        paypal_available = self.paypal_available

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "providers": providers,
                "stripe_publishable_key": stripe_publishable_key,
                "card_capture_available": card_capture_available,
                "paypal_client_id": paypal_client_id,
                "paypal_available": paypal_available,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.payment_config_provider import PaymentConfigProvider  # noqa: PLC0415

        d = dict(src_dict)
        providers = []
        _providers = d.pop("providers")
        for providers_item_data in _providers:
            providers_item = PaymentConfigProvider.from_dict(providers_item_data)

            providers.append(providers_item)

        stripe_publishable_key = d.pop("stripe_publishable_key")

        card_capture_available = d.pop("card_capture_available")

        paypal_client_id = d.pop("paypal_client_id")

        paypal_available = d.pop("paypal_available")

        payment_config = cls(
            providers=providers,
            stripe_publishable_key=stripe_publishable_key,
            card_capture_available=card_capture_available,
            paypal_client_id=paypal_client_id,
            paypal_available=paypal_available,
        )

        payment_config.additional_properties = d
        return payment_config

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
