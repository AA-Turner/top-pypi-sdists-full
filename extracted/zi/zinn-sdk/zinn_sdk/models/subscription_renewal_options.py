from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.crypto_auto_renew_state import CryptoAutoRenewState
    from ..models.prepay_quote import PrepayQuote


T = TypeVar("T", bound="SubscriptionRenewalOptions")


@_attrs_define
class SubscriptionRenewalOptions:
    """One subscription's renewal card: its crypto auto-renew state and its one-period prepay quote (or why it cannot be
    prepaid).

        Attributes:
            subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
                0190f1a2-3b4c-7d8e-9f01-234567890abc.
            crypto_auto_renew (CryptoAutoRenewState):
            prepay_quote (None | PrepayQuote): The quote for one period, or null when it cannot be prepaid.
            prepay_refusal_code (None | str): Why it cannot be prepaid (`NOT_PREPAYABLE`, `RAIL_NOT_SUPPORTED`,
                `ARREARS_OUTSTANDING`, …) — the code the single quote's 422 carries. Null when `prepay_quote` is set.
            prepay_refusal_message (None | str): The sentence that goes with `prepay_refusal_code`.
            paypal_auto_renew_offered (bool | Unset): Whether PayPal is offered as an automatic renewal method for this
                account; false where its market row withholds PayPal renewals (DAY-0039).
    """

    subscription_id: UUID
    crypto_auto_renew: CryptoAutoRenewState
    prepay_quote: None | PrepayQuote
    prepay_refusal_code: None | str
    prepay_refusal_message: None | str
    paypal_auto_renew_offered: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.prepay_quote import PrepayQuote  # noqa: PLC0415

        subscription_id = str(self.subscription_id)

        crypto_auto_renew = self.crypto_auto_renew.to_dict()

        prepay_quote: dict[str, Any] | None
        if isinstance(self.prepay_quote, PrepayQuote):
            prepay_quote = self.prepay_quote.to_dict()
        else:
            prepay_quote = self.prepay_quote

        prepay_refusal_code: None | str
        prepay_refusal_code = self.prepay_refusal_code

        prepay_refusal_message: None | str
        prepay_refusal_message = self.prepay_refusal_message

        paypal_auto_renew_offered = self.paypal_auto_renew_offered

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription_id": subscription_id,
                "crypto_auto_renew": crypto_auto_renew,
                "prepay_quote": prepay_quote,
                "prepay_refusal_code": prepay_refusal_code,
                "prepay_refusal_message": prepay_refusal_message,
            }
        )
        if paypal_auto_renew_offered is not UNSET:
            field_dict["paypal_auto_renew_offered"] = paypal_auto_renew_offered

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.crypto_auto_renew_state import CryptoAutoRenewState  # noqa: PLC0415
        from ..models.prepay_quote import PrepayQuote  # noqa: PLC0415

        d = dict(src_dict)
        subscription_id = UUID(d.pop("subscription_id"))

        crypto_auto_renew = CryptoAutoRenewState.from_dict(d.pop("crypto_auto_renew"))

        def _parse_prepay_quote(data: object) -> None | PrepayQuote:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                prepay_quote_type_0 = PrepayQuote.from_dict(data)

                return prepay_quote_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | PrepayQuote, data)

        prepay_quote = _parse_prepay_quote(d.pop("prepay_quote"))

        def _parse_prepay_refusal_code(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        prepay_refusal_code = _parse_prepay_refusal_code(d.pop("prepay_refusal_code"))

        def _parse_prepay_refusal_message(data: object) -> None | str:
            if data is None:
                return data
            return cast(None | str, data)

        prepay_refusal_message = _parse_prepay_refusal_message(d.pop("prepay_refusal_message"))

        paypal_auto_renew_offered = d.pop("paypal_auto_renew_offered", UNSET)

        subscription_renewal_options = cls(
            subscription_id=subscription_id,
            crypto_auto_renew=crypto_auto_renew,
            prepay_quote=prepay_quote,
            prepay_refusal_code=prepay_refusal_code,
            prepay_refusal_message=prepay_refusal_message,
            paypal_auto_renew_offered=paypal_auto_renew_offered,
        )

        subscription_renewal_options.additional_properties = d
        return subscription_renewal_options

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
