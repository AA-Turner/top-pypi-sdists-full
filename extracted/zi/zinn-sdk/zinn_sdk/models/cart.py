from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.cart_status import CartStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.cart_coupon import CartCoupon
    from ..models.cart_line import CartLine
    from ..models.money_amount import MoneyAmount


T = TypeVar("T", bound="Cart")


@_attrs_define
class Cart:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (CartStatus):
        lines (list[CartLine]):
        subtotal (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        discount (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        total (MoneyAmount): A money value — integer minor units + an ISO 4217 code (CLAUDE.md §2.8).
        created_at (datetime.datetime):
        currency (None | str | Unset): Fixed when the cart is opened, from `CartCreate.currency` or the `X-Zinn-
            Currency` header, and then locked — every line must match it. Null only on a legacy cart created before carts
            carried one (the currency used to be set by whichever call site added the first line, which defaulted to USD
            however the customer had been quoted — #501).
        product_line (None | str | Unset):
        promo_code (None | str | Unset): The discount code typed into this basket (docs/1311), or null.
        coupon (CartCoupon | None | Unset): What the typed hosting/SEO coupon did to this basket, or null when no coupon
            code is typed (a domain promotion code is reported on its lines instead).
        updated_at (datetime.datetime | Unset):
    """

    id: UUID
    org_id: UUID
    status: CartStatus
    lines: list[CartLine]
    subtotal: MoneyAmount
    discount: MoneyAmount
    total: MoneyAmount
    created_at: datetime.datetime
    currency: None | str | Unset = UNSET
    product_line: None | str | Unset = UNSET
    promo_code: None | str | Unset = UNSET
    coupon: CartCoupon | None | Unset = UNSET
    updated_at: datetime.datetime | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.cart_coupon import CartCoupon  # noqa: PLC0415

        id = str(self.id)

        org_id = str(self.org_id)

        status = self.status.value

        lines = []
        for lines_item_data in self.lines:
            lines_item = lines_item_data.to_dict()
            lines.append(lines_item)

        subtotal = self.subtotal.to_dict()

        discount = self.discount.to_dict()

        total = self.total.to_dict()

        created_at = self.created_at.isoformat()

        currency: None | str | Unset
        if isinstance(self.currency, Unset):
            currency = UNSET
        else:
            currency = self.currency

        product_line: None | str | Unset
        if isinstance(self.product_line, Unset):
            product_line = UNSET
        else:
            product_line = self.product_line

        promo_code: None | str | Unset
        if isinstance(self.promo_code, Unset):
            promo_code = UNSET
        else:
            promo_code = self.promo_code

        coupon: dict[str, Any] | None | Unset
        if isinstance(self.coupon, Unset):
            coupon = UNSET
        elif isinstance(self.coupon, CartCoupon):
            coupon = self.coupon.to_dict()
        else:
            coupon = self.coupon

        updated_at: str | Unset = UNSET
        if not isinstance(self.updated_at, Unset):
            updated_at = self.updated_at.isoformat()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "org_id": org_id,
                "status": status,
                "lines": lines,
                "subtotal": subtotal,
                "discount": discount,
                "total": total,
                "created_at": created_at,
            }
        )
        if currency is not UNSET:
            field_dict["currency"] = currency
        if product_line is not UNSET:
            field_dict["product_line"] = product_line
        if promo_code is not UNSET:
            field_dict["promo_code"] = promo_code
        if coupon is not UNSET:
            field_dict["coupon"] = coupon
        if updated_at is not UNSET:
            field_dict["updated_at"] = updated_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.cart_coupon import CartCoupon  # noqa: PLC0415
        from ..models.cart_line import CartLine  # noqa: PLC0415
        from ..models.money_amount import MoneyAmount  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        org_id = UUID(d.pop("org_id"))

        status = CartStatus(d.pop("status"))

        lines = []
        _lines = d.pop("lines")
        for lines_item_data in _lines:
            lines_item = CartLine.from_dict(lines_item_data)

            lines.append(lines_item)

        subtotal = MoneyAmount.from_dict(d.pop("subtotal"))

        discount = MoneyAmount.from_dict(d.pop("discount"))

        total = MoneyAmount.from_dict(d.pop("total"))

        created_at = datetime.datetime.fromisoformat(d.pop("created_at"))

        def _parse_currency(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        currency = _parse_currency(d.pop("currency", UNSET))

        def _parse_product_line(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        product_line = _parse_product_line(d.pop("product_line", UNSET))

        def _parse_promo_code(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        promo_code = _parse_promo_code(d.pop("promo_code", UNSET))

        def _parse_coupon(data: object) -> CartCoupon | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                coupon_type_0 = CartCoupon.from_dict(data)

                return coupon_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(CartCoupon | None | Unset, data)

        coupon = _parse_coupon(d.pop("coupon", UNSET))

        _updated_at = d.pop("updated_at", UNSET)
        updated_at: datetime.datetime | Unset
        if isinstance(_updated_at, Unset):
            updated_at = UNSET
        else:
            updated_at = datetime.datetime.fromisoformat(_updated_at)

        cart = cls(
            id=id,
            org_id=org_id,
            status=status,
            lines=lines,
            subtotal=subtotal,
            discount=discount,
            total=total,
            created_at=created_at,
            currency=currency,
            product_line=product_line,
            promo_code=promo_code,
            coupon=coupon,
            updated_at=updated_at,
        )

        cart.additional_properties = d
        return cart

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
