from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.store_event_input_customer import StoreEventInputCustomer
    from ..models.store_event_input_marketing_consent import StoreEventInputMarketingConsent
    from ..models.store_event_input_product import StoreEventInputProduct
    from ..models.store_event_input_refund import StoreEventInputRefund
    from ..models.store_event_input_totals import StoreEventInputTotals


T = TypeVar("T", bound="StoreEventInput")


@_attrs_define
class StoreEventInput:
    """
    Attributes:
        id (str): The idempotency key.
        kind (str): order_received, payment_confirmed, on_hold, shipped, completed, ready_for_pickup, payment_failed,
            cancelled or refunded; the Campaigns flow kinds cart_abandoned, cart_recovered, order_placed and product_viewed;
            any other kind is stored and skipped.
        occurred_at (datetime.datetime):
        integration (str | Unset):
        ref (str | Unset):
        order_number (str | Unset):
        locale (str | Unset): The shopper's language (BCP 47), e.g. ar.
        store_name (str | Unset):
        tracking_url (str | Unset):
        pay_url (str | Unset): The payment_failed pay-again link, in the shopper's language.
        order_url (str | Unset): The shopper's order page on the store, in their language (Tranzly, WPML, Polylang or
            TranslatePress adapt it). Appended to order_received and completed messages; omit it and the message carries no
            link.
        customer (StoreEventInputCustomer | Unset):
        cart_key (str | Unset): The store's cart reference (cart_abandoned, cart_recovered).
        cart_url (str | Unset): The shopper's restore-cart link. Kept as the contact's {{cart_url}} only when it is
            https on the store's own host.
        product (StoreEventInputProduct | Unset): The product viewed (product_viewed).
        marketing_consent (StoreEventInputMarketingConsent | Unset): The shopper's marketing tick, as the store captured
            it. A flow enrols only when `ticked` is true, `channel` is email and `captured_at` is at or before
            `occurred_at`.
        totals (StoreEventInputTotals | Unset):
        refund (StoreEventInputRefund | Unset):
    """

    id: str
    kind: str
    occurred_at: datetime.datetime
    integration: str | Unset = UNSET
    ref: str | Unset = UNSET
    order_number: str | Unset = UNSET
    locale: str | Unset = UNSET
    store_name: str | Unset = UNSET
    tracking_url: str | Unset = UNSET
    pay_url: str | Unset = UNSET
    order_url: str | Unset = UNSET
    customer: StoreEventInputCustomer | Unset = UNSET
    cart_key: str | Unset = UNSET
    cart_url: str | Unset = UNSET
    product: StoreEventInputProduct | Unset = UNSET
    marketing_consent: StoreEventInputMarketingConsent | Unset = UNSET
    totals: StoreEventInputTotals | Unset = UNSET
    refund: StoreEventInputRefund | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = self.id

        kind = self.kind

        occurred_at = self.occurred_at.isoformat()

        integration = self.integration

        ref = self.ref

        order_number = self.order_number

        locale = self.locale

        store_name = self.store_name

        tracking_url = self.tracking_url

        pay_url = self.pay_url

        order_url = self.order_url

        customer: dict[str, Any] | Unset = UNSET
        if not isinstance(self.customer, Unset):
            customer = self.customer.to_dict()

        cart_key = self.cart_key

        cart_url = self.cart_url

        product: dict[str, Any] | Unset = UNSET
        if not isinstance(self.product, Unset):
            product = self.product.to_dict()

        marketing_consent: dict[str, Any] | Unset = UNSET
        if not isinstance(self.marketing_consent, Unset):
            marketing_consent = self.marketing_consent.to_dict()

        totals: dict[str, Any] | Unset = UNSET
        if not isinstance(self.totals, Unset):
            totals = self.totals.to_dict()

        refund: dict[str, Any] | Unset = UNSET
        if not isinstance(self.refund, Unset):
            refund = self.refund.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "kind": kind,
                "occurred_at": occurred_at,
            }
        )
        if integration is not UNSET:
            field_dict["integration"] = integration
        if ref is not UNSET:
            field_dict["ref"] = ref
        if order_number is not UNSET:
            field_dict["order_number"] = order_number
        if locale is not UNSET:
            field_dict["locale"] = locale
        if store_name is not UNSET:
            field_dict["store_name"] = store_name
        if tracking_url is not UNSET:
            field_dict["tracking_url"] = tracking_url
        if pay_url is not UNSET:
            field_dict["pay_url"] = pay_url
        if order_url is not UNSET:
            field_dict["order_url"] = order_url
        if customer is not UNSET:
            field_dict["customer"] = customer
        if cart_key is not UNSET:
            field_dict["cart_key"] = cart_key
        if cart_url is not UNSET:
            field_dict["cart_url"] = cart_url
        if product is not UNSET:
            field_dict["product"] = product
        if marketing_consent is not UNSET:
            field_dict["marketing_consent"] = marketing_consent
        if totals is not UNSET:
            field_dict["totals"] = totals
        if refund is not UNSET:
            field_dict["refund"] = refund

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.store_event_input_customer import StoreEventInputCustomer  # noqa: PLC0415
        from ..models.store_event_input_marketing_consent import StoreEventInputMarketingConsent  # noqa: PLC0415
        from ..models.store_event_input_product import StoreEventInputProduct  # noqa: PLC0415
        from ..models.store_event_input_refund import StoreEventInputRefund  # noqa: PLC0415
        from ..models.store_event_input_totals import StoreEventInputTotals  # noqa: PLC0415

        d = dict(src_dict)
        id = d.pop("id")

        kind = d.pop("kind")

        occurred_at = datetime.datetime.fromisoformat(d.pop("occurred_at"))

        integration = d.pop("integration", UNSET)

        ref = d.pop("ref", UNSET)

        order_number = d.pop("order_number", UNSET)

        locale = d.pop("locale", UNSET)

        store_name = d.pop("store_name", UNSET)

        tracking_url = d.pop("tracking_url", UNSET)

        pay_url = d.pop("pay_url", UNSET)

        order_url = d.pop("order_url", UNSET)

        _customer = d.pop("customer", UNSET)
        customer: StoreEventInputCustomer | Unset
        if isinstance(_customer, Unset):
            customer = UNSET
        else:
            customer = StoreEventInputCustomer.from_dict(_customer)

        cart_key = d.pop("cart_key", UNSET)

        cart_url = d.pop("cart_url", UNSET)

        _product = d.pop("product", UNSET)
        product: StoreEventInputProduct | Unset
        if isinstance(_product, Unset):
            product = UNSET
        else:
            product = StoreEventInputProduct.from_dict(_product)

        _marketing_consent = d.pop("marketing_consent", UNSET)
        marketing_consent: StoreEventInputMarketingConsent | Unset
        if isinstance(_marketing_consent, Unset):
            marketing_consent = UNSET
        else:
            marketing_consent = StoreEventInputMarketingConsent.from_dict(_marketing_consent)

        _totals = d.pop("totals", UNSET)
        totals: StoreEventInputTotals | Unset
        if isinstance(_totals, Unset):
            totals = UNSET
        else:
            totals = StoreEventInputTotals.from_dict(_totals)

        _refund = d.pop("refund", UNSET)
        refund: StoreEventInputRefund | Unset
        if isinstance(_refund, Unset):
            refund = UNSET
        else:
            refund = StoreEventInputRefund.from_dict(_refund)

        store_event_input = cls(
            id=id,
            kind=kind,
            occurred_at=occurred_at,
            integration=integration,
            ref=ref,
            order_number=order_number,
            locale=locale,
            store_name=store_name,
            tracking_url=tracking_url,
            pay_url=pay_url,
            order_url=order_url,
            customer=customer,
            cart_key=cart_key,
            cart_url=cart_url,
            product=product,
            marketing_consent=marketing_consent,
            totals=totals,
            refund=refund,
        )

        store_event_input.additional_properties = d
        return store_event_input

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
