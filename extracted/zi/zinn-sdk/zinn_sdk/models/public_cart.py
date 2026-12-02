from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.public_cart_status import PublicCartStatus
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.public_cart_item import PublicCartItem
    from ..models.public_cart_totals import PublicCartTotals


T = TypeVar("T", bound="PublicCart")


@_attrs_define
class PublicCart:
    """
    Attributes:
        id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (PublicCartStatus):
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md §2.8). Example: USD.
        expires_at (datetime.datetime): After this the cart is gone — reads 404 whether or not it has been purged.
        items (list[PublicCartItem]):
        totals (PublicCartTotals): Pre-tax totals. Tax appears on the order, once a billing country exists.
        token (str | Unset): The bearer token. Returned **only** from `createPublicCart` — it is absent on every
            subsequent read, because only its digest is stored.
        product_line (None | str | Unset):
    """

    id: UUID
    status: PublicCartStatus
    currency: str
    expires_at: datetime.datetime
    items: list[PublicCartItem]
    totals: PublicCartTotals
    token: str | Unset = UNSET
    product_line: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        status = self.status.value

        currency = self.currency

        expires_at = self.expires_at.isoformat()

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        totals = self.totals.to_dict()

        token = self.token

        product_line: None | str | Unset
        if isinstance(self.product_line, Unset):
            product_line = UNSET
        else:
            product_line = self.product_line

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "status": status,
                "currency": currency,
                "expires_at": expires_at,
                "items": items,
                "totals": totals,
            }
        )
        if token is not UNSET:
            field_dict["token"] = token
        if product_line is not UNSET:
            field_dict["product_line"] = product_line

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.public_cart_item import PublicCartItem  # noqa: PLC0415
        from ..models.public_cart_totals import PublicCartTotals  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        status = PublicCartStatus(d.pop("status"))

        currency = d.pop("currency")

        expires_at = datetime.datetime.fromisoformat(d.pop("expires_at"))

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = PublicCartItem.from_dict(items_item_data)

            items.append(items_item)

        totals = PublicCartTotals.from_dict(d.pop("totals"))

        token = d.pop("token", UNSET)

        def _parse_product_line(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        product_line = _parse_product_line(d.pop("product_line", UNSET))

        public_cart = cls(
            id=id,
            status=status,
            currency=currency,
            expires_at=expires_at,
            items=items,
            totals=totals,
            token=token,
            product_line=product_line,
        )

        public_cart.additional_properties = d
        return public_cart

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
