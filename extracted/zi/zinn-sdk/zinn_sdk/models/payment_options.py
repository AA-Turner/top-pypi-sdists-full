from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.order_top_up_offer_type_0 import OrderTopUpOfferType0
    from ..models.payment_options_charge_currencies import PaymentOptionsChargeCurrencies
    from ..models.payment_options_crypto_usd_type_0 import PaymentOptionsCryptoUsdType0
    from ..models.payment_options_pay_refusal_type_0 import PaymentOptionsPayRefusalType0


T = TypeVar("T", bound="PaymentOptions")


@_attrs_define
class PaymentOptions:
    """The payment rails a purchase may be settled on, most-preferred first. Returned by both `getPaymentOptions` (before
    an order exists — the checkout picker) and `getOrderPaymentOptions` (an order already placed), which answer with one
    function so a screen can never offer a rail the charge path then refuses.

        Attributes:
            gateways (list[str]): Provider codes (`stripe`, `paypal`, `nowpayments`). Never empty — `stripe` is always
                present, because an unreadable provider registry must not be reported as "nothing is enabled".
            charge_currencies (PaymentOptionsChargeCurrencies | Unset): The ISO currency each offered rail CHARGES in, keyed
                by provider code. Equal to the purchase currency for a card rail; `USD` for a rail that cannot present it
                (PayPal outside its currencies) and always `USD` for crypto. The price stays in the purchase currency; the
                screen shows the USD figure with the local amount as "≈". Example: {'stripe': 'UZS', 'paypal': 'USD',
                'nowpayments': 'USD'}.
            usd_rate (None | str | Unset): Decimal string: one major unit of the purchase currency in USD, at today's stored
                rate. Present only when some rail charges USD for a non-USD purchase; `null` when none does or no rate is stored
                (the screen then names the currency without an amount, and the charge refuses before any money moves). The rate
                actually charged is recorded on the payment and stamped on the invoice. Example: 0.0000785.
            top_up_and_pay (None | OrderTopUpOfferType0 | Unset): `getOrderPaymentOptions` only. The credit a saved card
                would add so account credit pays this whole order (`topUpAndPayOrder`); `null` when not offered (settled, credit
                already covers it, a reseller's client, or the card rail cannot pay it).
            crypto_usd (None | PaymentOptionsCryptoUsdType0 | Unset): `getOrderPaymentOptions` only (crypto is USD only at
                checkout). `null` when crypto is not offered for this order or the order is already USD. Otherwise either the
                EXACT USD quote a crypto payment would charge (`available: true`), which the customer confirms by sending
                `total_minor` as `payOrder.expected_usd_total_minor`, or `available: false` with why this order cannot be
                switched to USD (crypto stays offered; the screen shows `message`).
            pay_refusal (None | PaymentOptionsPayRefusalType0 | Unset): `getOrderPaymentOptions` only. Why `payOrder` would
                refuse this order BEFORE any gateway is chosen, so the pay screen says so up front instead of collecting a card
                first: `refusal.commerce.orderDomainAlreadyHosted` (the order would host a domain the organization already hosts
                on a live plan) or `refusal.commerce.periodAlreadyPaid` (another order already paid the plan period this order
                sells). `payOrder` answers `409` with the same key. `null` when nothing known refuses it. The key and params
                render in the reader's language; `message` is the English sentence.
    """

    gateways: list[str]
    charge_currencies: PaymentOptionsChargeCurrencies | Unset = UNSET
    usd_rate: None | str | Unset = UNSET
    top_up_and_pay: None | OrderTopUpOfferType0 | Unset = UNSET
    crypto_usd: None | PaymentOptionsCryptoUsdType0 | Unset = UNSET
    pay_refusal: None | PaymentOptionsPayRefusalType0 | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.order_top_up_offer_type_0 import OrderTopUpOfferType0  # noqa: PLC0415
        from ..models.payment_options_crypto_usd_type_0 import PaymentOptionsCryptoUsdType0  # noqa: PLC0415
        from ..models.payment_options_pay_refusal_type_0 import PaymentOptionsPayRefusalType0  # noqa: PLC0415

        gateways = self.gateways

        charge_currencies: dict[str, Any] | Unset = UNSET
        if not isinstance(self.charge_currencies, Unset):
            charge_currencies = self.charge_currencies.to_dict()

        usd_rate: None | str | Unset
        if isinstance(self.usd_rate, Unset):
            usd_rate = UNSET
        else:
            usd_rate = self.usd_rate

        top_up_and_pay: dict[str, Any] | None | Unset
        if isinstance(self.top_up_and_pay, Unset):
            top_up_and_pay = UNSET
        elif isinstance(self.top_up_and_pay, OrderTopUpOfferType0):
            top_up_and_pay = self.top_up_and_pay.to_dict()
        else:
            top_up_and_pay = self.top_up_and_pay

        crypto_usd: dict[str, Any] | None | Unset
        if isinstance(self.crypto_usd, Unset):
            crypto_usd = UNSET
        elif isinstance(self.crypto_usd, PaymentOptionsCryptoUsdType0):
            crypto_usd = self.crypto_usd.to_dict()
        else:
            crypto_usd = self.crypto_usd

        pay_refusal: dict[str, Any] | None | Unset
        if isinstance(self.pay_refusal, Unset):
            pay_refusal = UNSET
        elif isinstance(self.pay_refusal, PaymentOptionsPayRefusalType0):
            pay_refusal = self.pay_refusal.to_dict()
        else:
            pay_refusal = self.pay_refusal

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "gateways": gateways,
            }
        )
        if charge_currencies is not UNSET:
            field_dict["charge_currencies"] = charge_currencies
        if usd_rate is not UNSET:
            field_dict["usd_rate"] = usd_rate
        if top_up_and_pay is not UNSET:
            field_dict["top_up_and_pay"] = top_up_and_pay
        if crypto_usd is not UNSET:
            field_dict["crypto_usd"] = crypto_usd
        if pay_refusal is not UNSET:
            field_dict["pay_refusal"] = pay_refusal

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.order_top_up_offer_type_0 import OrderTopUpOfferType0  # noqa: PLC0415
        from ..models.payment_options_charge_currencies import PaymentOptionsChargeCurrencies  # noqa: PLC0415
        from ..models.payment_options_crypto_usd_type_0 import PaymentOptionsCryptoUsdType0  # noqa: PLC0415
        from ..models.payment_options_pay_refusal_type_0 import PaymentOptionsPayRefusalType0  # noqa: PLC0415

        d = dict(src_dict)
        gateways = cast(list[str], d.pop("gateways"))

        _charge_currencies = d.pop("charge_currencies", UNSET)
        charge_currencies: PaymentOptionsChargeCurrencies | Unset
        if isinstance(_charge_currencies, Unset):
            charge_currencies = UNSET
        else:
            charge_currencies = PaymentOptionsChargeCurrencies.from_dict(_charge_currencies)

        def _parse_usd_rate(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        usd_rate = _parse_usd_rate(d.pop("usd_rate", UNSET))

        def _parse_top_up_and_pay(data: object) -> None | OrderTopUpOfferType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                componentsschemas_order_top_up_offer_type_0 = OrderTopUpOfferType0.from_dict(data)

                return componentsschemas_order_top_up_offer_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | OrderTopUpOfferType0 | Unset, data)

        top_up_and_pay = _parse_top_up_and_pay(d.pop("top_up_and_pay", UNSET))

        def _parse_crypto_usd(data: object) -> None | PaymentOptionsCryptoUsdType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                crypto_usd_type_0 = PaymentOptionsCryptoUsdType0.from_dict(data)

                return crypto_usd_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PaymentOptionsCryptoUsdType0 | Unset, data)

        crypto_usd = _parse_crypto_usd(d.pop("crypto_usd", UNSET))

        def _parse_pay_refusal(data: object) -> None | PaymentOptionsPayRefusalType0 | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                pay_refusal_type_0 = PaymentOptionsPayRefusalType0.from_dict(data)

                return pay_refusal_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PaymentOptionsPayRefusalType0 | Unset, data)

        pay_refusal = _parse_pay_refusal(d.pop("pay_refusal", UNSET))

        payment_options = cls(
            gateways=gateways,
            charge_currencies=charge_currencies,
            usd_rate=usd_rate,
            top_up_and_pay=top_up_and_pay,
            crypto_usd=crypto_usd,
            pay_refusal=pay_refusal,
        )

        payment_options.additional_properties = d
        return payment_options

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
