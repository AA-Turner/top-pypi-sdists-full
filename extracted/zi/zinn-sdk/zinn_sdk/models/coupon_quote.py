from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.coupon_quote_kind_type_1 import CouponQuoteKindType1
from ..models.coupon_quote_kind_type_2_type_1 import CouponQuoteKindType2Type1
from ..models.coupon_quote_kind_type_3_type_1 import CouponQuoteKindType3Type1
from ..models.coupon_quote_scope_type_1 import CouponQuoteScopeType1
from ..models.coupon_quote_scope_type_2_type_1 import CouponQuoteScopeType2Type1
from ..models.coupon_quote_scope_type_3_type_1 import CouponQuoteScopeType3Type1
from ..models.coupon_reason_type_1 import CouponReasonType1
from ..models.coupon_reason_type_2_type_1 import CouponReasonType2Type1
from ..models.coupon_reason_type_3_type_1 import CouponReasonType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.coupon_quote_items_item import CouponQuoteItemsItem
    from ..models.coupon_quote_offer import CouponQuoteOffer


T = TypeVar("T", bound="CouponQuote")


@_attrs_define
class CouponQuote:
    """
    Attributes:
        code (str):
        valid (bool):
        reason (CouponReasonType1 | CouponReasonType2Type1 | CouponReasonType3Type1 | None): Why a code does not apply
            (null when it does). Stable values the surfaces translate.
        currency (str):
        items (list[CouponQuoteItemsItem]):
        discount_total_minor (int):
        message (None | str | Unset):
        kind (CouponQuoteKindType1 | CouponQuoteKindType2Type1 | CouponQuoteKindType3Type1 | None | Unset): `bonus` = a
            promotion's code that takes nothing off at checkout (its benefit is granted later, e.g. free months after the
            paid ones); read `offer` for what it gives.
        percent_off (int | None | Unset):
        amount_off_minor (int | None | Unset):
        amount_off_currency (None | str | Unset):
        scope (CouponQuoteScopeType1 | CouponQuoteScopeType2Type1 | CouponQuoteScopeType3Type1 | None | Unset):
        offer (CouponQuoteOffer | None | Unset): the live promotion a valid code stands for, when it gives free months.
            Also present when the code is refused as `not_eligible` (e.g. "3 months free" on an annual line, whose first
            period is longer than its free months), so the checkout can tell the customer to choose monthly billing. `null`
            for a plain percent/fixed code, any other refusal or a promotion that is not live.
    """

    code: str
    valid: bool
    reason: CouponReasonType1 | CouponReasonType2Type1 | CouponReasonType3Type1 | None
    currency: str
    items: list[CouponQuoteItemsItem]
    discount_total_minor: int
    message: None | str | Unset = UNSET
    kind: CouponQuoteKindType1 | CouponQuoteKindType2Type1 | CouponQuoteKindType3Type1 | None | Unset = UNSET
    percent_off: int | None | Unset = UNSET
    amount_off_minor: int | None | Unset = UNSET
    amount_off_currency: None | str | Unset = UNSET
    scope: CouponQuoteScopeType1 | CouponQuoteScopeType2Type1 | CouponQuoteScopeType3Type1 | None | Unset = UNSET
    offer: CouponQuoteOffer | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.coupon_quote_offer import CouponQuoteOffer  # noqa: PLC0415

        code = self.code

        valid = self.valid

        reason: None | str
        if isinstance(self.reason, CouponReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, CouponReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, CouponReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        currency = self.currency

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        discount_total_minor = self.discount_total_minor

        message: None | str | Unset
        if isinstance(self.message, Unset):
            message = UNSET
        else:
            message = self.message

        kind: None | str | Unset
        if isinstance(self.kind, Unset):
            kind = UNSET
        elif isinstance(self.kind, CouponQuoteKindType1):
            kind = self.kind.value
        elif isinstance(self.kind, CouponQuoteKindType2Type1):
            kind = self.kind.value
        elif isinstance(self.kind, CouponQuoteKindType3Type1):
            kind = self.kind.value
        else:
            kind = self.kind

        percent_off: int | None | Unset
        if isinstance(self.percent_off, Unset):
            percent_off = UNSET
        else:
            percent_off = self.percent_off

        amount_off_minor: int | None | Unset
        if isinstance(self.amount_off_minor, Unset):
            amount_off_minor = UNSET
        else:
            amount_off_minor = self.amount_off_minor

        amount_off_currency: None | str | Unset
        if isinstance(self.amount_off_currency, Unset):
            amount_off_currency = UNSET
        else:
            amount_off_currency = self.amount_off_currency

        scope: None | str | Unset
        if isinstance(self.scope, Unset):
            scope = UNSET
        elif isinstance(self.scope, CouponQuoteScopeType1):
            scope = self.scope.value
        elif isinstance(self.scope, CouponQuoteScopeType2Type1):
            scope = self.scope.value
        elif isinstance(self.scope, CouponQuoteScopeType3Type1):
            scope = self.scope.value
        else:
            scope = self.scope

        offer: dict[str, Any] | None | Unset
        if isinstance(self.offer, Unset):
            offer = UNSET
        elif isinstance(self.offer, CouponQuoteOffer):
            offer = self.offer.to_dict()
        else:
            offer = self.offer

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "valid": valid,
                "reason": reason,
                "currency": currency,
                "items": items,
                "discount_total_minor": discount_total_minor,
            }
        )
        if message is not UNSET:
            field_dict["message"] = message
        if kind is not UNSET:
            field_dict["kind"] = kind
        if percent_off is not UNSET:
            field_dict["percent_off"] = percent_off
        if amount_off_minor is not UNSET:
            field_dict["amount_off_minor"] = amount_off_minor
        if amount_off_currency is not UNSET:
            field_dict["amount_off_currency"] = amount_off_currency
        if scope is not UNSET:
            field_dict["scope"] = scope
        if offer is not UNSET:
            field_dict["offer"] = offer

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.coupon_quote_items_item import CouponQuoteItemsItem  # noqa: PLC0415
        from ..models.coupon_quote_offer import CouponQuoteOffer  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        valid = d.pop("valid")

        def _parse_reason(data: object) -> CouponReasonType1 | CouponReasonType2Type1 | CouponReasonType3Type1 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                componentsschemas_coupon_reason_type_1 = CouponReasonType1(data)

                return componentsschemas_coupon_reason_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                componentsschemas_coupon_reason_type_2_type_1 = CouponReasonType2Type1(data)

                return componentsschemas_coupon_reason_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                componentsschemas_coupon_reason_type_3_type_1 = CouponReasonType3Type1(data)

                return componentsschemas_coupon_reason_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CouponReasonType1 | CouponReasonType2Type1 | CouponReasonType3Type1 | None, data)

        reason = _parse_reason(d.pop("reason"))

        currency = d.pop("currency")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = CouponQuoteItemsItem.from_dict(items_item_data)

            items.append(items_item)

        discount_total_minor = d.pop("discount_total_minor")

        def _parse_message(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        message = _parse_message(d.pop("message", UNSET))

        def _parse_kind(
            data: object,
        ) -> CouponQuoteKindType1 | CouponQuoteKindType2Type1 | CouponQuoteKindType3Type1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                kind_type_1 = CouponQuoteKindType1(data)

                return kind_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                kind_type_2_type_1 = CouponQuoteKindType2Type1(data)

                return kind_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                kind_type_3_type_1 = CouponQuoteKindType3Type1(data)

                return kind_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                CouponQuoteKindType1 | CouponQuoteKindType2Type1 | CouponQuoteKindType3Type1 | None | Unset, data
            )

        kind = _parse_kind(d.pop("kind", UNSET))

        def _parse_percent_off(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        percent_off = _parse_percent_off(d.pop("percent_off", UNSET))

        def _parse_amount_off_minor(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        amount_off_minor = _parse_amount_off_minor(d.pop("amount_off_minor", UNSET))

        def _parse_amount_off_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        amount_off_currency = _parse_amount_off_currency(d.pop("amount_off_currency", UNSET))

        def _parse_scope(
            data: object,
        ) -> CouponQuoteScopeType1 | CouponQuoteScopeType2Type1 | CouponQuoteScopeType3Type1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_1 = CouponQuoteScopeType1(data)

                return scope_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_2_type_1 = CouponQuoteScopeType2Type1(data)

                return scope_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_3_type_1 = CouponQuoteScopeType3Type1(data)

                return scope_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                CouponQuoteScopeType1 | CouponQuoteScopeType2Type1 | CouponQuoteScopeType3Type1 | None | Unset, data
            )

        scope = _parse_scope(d.pop("scope", UNSET))

        def _parse_offer(data: object) -> CouponQuoteOffer | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                offer_type_1 = CouponQuoteOffer.from_dict(data)

                return offer_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CouponQuoteOffer | None | Unset, data)

        offer = _parse_offer(d.pop("offer", UNSET))

        coupon_quote = cls(
            code=code,
            valid=valid,
            reason=reason,
            currency=currency,
            items=items,
            discount_total_minor=discount_total_minor,
            message=message,
            kind=kind,
            percent_off=percent_off,
            amount_off_minor=amount_off_minor,
            amount_off_currency=amount_off_currency,
            scope=scope,
            offer=offer,
        )

        coupon_quote.additional_properties = d
        return coupon_quote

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
