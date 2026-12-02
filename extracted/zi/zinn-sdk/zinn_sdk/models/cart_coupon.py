from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cart_coupon_kind_type_1 import CartCouponKindType1
from ..models.cart_coupon_kind_type_2_type_1 import CartCouponKindType2Type1
from ..models.cart_coupon_kind_type_3_type_1 import CartCouponKindType3Type1
from ..models.cart_coupon_scope_type_1 import CartCouponScopeType1
from ..models.cart_coupon_scope_type_2_type_1 import CartCouponScopeType2Type1
from ..models.cart_coupon_scope_type_3_type_1 import CartCouponScopeType3Type1
from ..models.coupon_reason_type_1 import CouponReasonType1
from ..models.coupon_reason_type_2_type_1 import CouponReasonType2Type1
from ..models.coupon_reason_type_3_type_1 import CouponReasonType3Type1
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="CartCoupon")


@_attrs_define
class CartCoupon:
    """
    Attributes:
        code (str):
        applied (bool): True when it took something off this basket.
        reason (CouponReasonType1 | CouponReasonType2Type1 | CouponReasonType3Type1 | None): Why a code does not apply
            (null when it does). Stable values the surfaces translate.
        discount (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        message (None | str | Unset): The English sentence for `reason`.
        kind (CartCouponKindType1 | CartCouponKindType2Type1 | CartCouponKindType3Type1 | None | Unset):
        percent_off (int | None | Unset):
        amount_off_minor (int | None | Unset):
        amount_off_currency (None | str | Unset):
        scope (CartCouponScopeType1 | CartCouponScopeType2Type1 | CartCouponScopeType3Type1 | None | Unset):
    """

    code: str
    applied: bool
    reason: CouponReasonType1 | CouponReasonType2Type1 | CouponReasonType3Type1 | None
    discount: MoneyAmount
    message: None | str | Unset = UNSET
    kind: CartCouponKindType1 | CartCouponKindType2Type1 | CartCouponKindType3Type1 | None | Unset = UNSET
    percent_off: int | None | Unset = UNSET
    amount_off_minor: int | None | Unset = UNSET
    amount_off_currency: None | str | Unset = UNSET
    scope: CartCouponScopeType1 | CartCouponScopeType2Type1 | CartCouponScopeType3Type1 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        code = self.code

        applied = self.applied

        reason: None | str
        if isinstance(self.reason, CouponReasonType1):
            reason = self.reason.value
        elif isinstance(self.reason, CouponReasonType2Type1):
            reason = self.reason.value
        elif isinstance(self.reason, CouponReasonType3Type1):
            reason = self.reason.value
        else:
            reason = self.reason

        discount = self.discount.to_dict()

        message: None | str | Unset
        if isinstance(self.message, Unset):
            message = UNSET
        else:
            message = self.message

        kind: None | str | Unset
        if isinstance(self.kind, Unset):
            kind = UNSET
        elif isinstance(self.kind, CartCouponKindType1):
            kind = self.kind.value
        elif isinstance(self.kind, CartCouponKindType2Type1):
            kind = self.kind.value
        elif isinstance(self.kind, CartCouponKindType3Type1):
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
        elif isinstance(self.scope, CartCouponScopeType1):
            scope = self.scope.value
        elif isinstance(self.scope, CartCouponScopeType2Type1):
            scope = self.scope.value
        elif isinstance(self.scope, CartCouponScopeType3Type1):
            scope = self.scope.value
        else:
            scope = self.scope

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "code": code,
                "applied": applied,
                "reason": reason,
                "discount": discount,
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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        code = d.pop("code")

        applied = d.pop("applied")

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

        discount = MoneyAmount.from_dict(d.pop("discount"))

        def _parse_message(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        message = _parse_message(d.pop("message", UNSET))

        def _parse_kind(
            data: object,
        ) -> CartCouponKindType1 | CartCouponKindType2Type1 | CartCouponKindType3Type1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                kind_type_1 = CartCouponKindType1(data)

                return kind_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                kind_type_2_type_1 = CartCouponKindType2Type1(data)

                return kind_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                kind_type_3_type_1 = CartCouponKindType3Type1(data)

                return kind_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CartCouponKindType1 | CartCouponKindType2Type1 | CartCouponKindType3Type1 | None | Unset, data)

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
        ) -> CartCouponScopeType1 | CartCouponScopeType2Type1 | CartCouponScopeType3Type1 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_1 = CartCouponScopeType1(data)

                return scope_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_2_type_1 = CartCouponScopeType2Type1(data)

                return scope_type_2_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            try:
                if not isinstance(data, str):
                    raise TypeError()
                scope_type_3_type_1 = CartCouponScopeType3Type1(data)

                return scope_type_3_type_1
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(
                CartCouponScopeType1 | CartCouponScopeType2Type1 | CartCouponScopeType3Type1 | None | Unset, data
            )

        scope = _parse_scope(d.pop("scope", UNSET))

        cart_coupon = cls(
            code=code,
            applied=applied,
            reason=reason,
            discount=discount,
            message=message,
            kind=kind,
            percent_off=percent_off,
            amount_off_minor=amount_off_minor,
            amount_off_currency=amount_off_currency,
            scope=scope,
        )

        cart_coupon.additional_properties = d
        return cart_coupon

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
