from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.tax_quote_request_items_item import TaxQuoteRequestItemsItem


T = TypeVar("T", bound="TaxQuoteRequest")


@_attrs_define
class TaxQuoteRequest:
    """Net amounts the caller already holds, to be rated for display (#1482). ⛔ Nothing here re-prices: the amounts come
    from the catalogue and come back rated, so this cannot become a second source of prices. Send exactly one of `items`
    (display-only previews: bounded, never charged) or `cart_id` (signed-in route only: the server re-prices the
    caller's own cart exactly as `GET /v1/carts/{cartId}` does and builds the lines itself, so a checkout figure never
    rests on client amounts). Both together, or neither, is a 422.

        Attributes:
            cart_id (UUID | Unset): Signed-in route only (the public route refuses it with a 422). The caller's own open
                cart; the quote rates its server-repriced lines (`ref` = line id, net = the line's `line_total_minor`) in the
                cart's currency. Another organisation's cart is a 404. Mutually exclusive with `items`.
            org_id (UUID | Unset): Signed-in route only, optional (the public route ignores it). The caller's ACTIVE
                organisation, as the dashboard's org switcher scopes every read: the quote is rated on that org's stored billing
                country and VAT status, and sold by that org's seller (a reseller's client is rated under its reseller, exactly
                as checkout rates it). Honoured only when the caller is a member of it or may pay for it
                (`billing.payment.manage`, which includes a reseller admin's client orgs); any other id is ignored (never looked
                up, never a 403), so a quote can never reveal another organisation's country. Without it, a caller with more
                than one membership is rated as a guest (CARTVAT-1121, RESELLERPAY C17).
            country (str | Unset): ISO 3166-1 alpha-2 destination. On the signed-in route this overrides the stored billing
                country (the customer may be pricing an address they have not saved). Omitted, the public route falls back to
                Cloudflare's `CF-IPCountry`; the signed-in route falls back to the stored billing country and then to `CF-
                IPCountry`, answering `estimated: true` for any figure not rated on the stored country (a signed-in customer
                with no saved address is shown the VAT their basket will carry rather than the net figure alone).
            vat_number (str | Unset): Public route only (the signed-in route prices on the stored billing profile and
                ignores it). The VAT number the visitor typed at checkout. It needs `country` in the body. A number that is
                malformed, longer than 32 characters, sent without a country, or whose prefix names another country is never
                sent to the registry and answers `vat_check.status: not_confirmed` (the quote itself is not refused; the
                checkout refuses a mismatched prefix with a `422`). The **server** asks the VAT registry (3 second cut-off;
                answers are cached by a hash of country and number, a confirmation for 24 hours, anything else for 10 minutes;
                lookups are rate-limited per visitor and per cart) and prices on its own answer: the caller never states whether
                the number is valid. The answer comes back as `vat_check`.
            cart_token (str | Unset): Public route only, optional. The visitor's guest cart token; used only to bound how
                many VAT registry lookups one cart may cause.
            currency (str | Unset): ISO 4217. Defaults to the `docs/29` §3.1 resolution for the request.
            per_item (bool | Unset): Absent means false. Which question is asked. `false` prices a BASKET exactly as its
                invoice will be rounded (VAT once per rate group, leftover cents by largest remainder), so the totals are what
                checkout charges: use it for a cart or checkout. `true` prices a LIST of independent items, each rated as its
                own one-item invoice, so an item shows the same cents whatever else is in the request: use it for a price list
                or plan table. The totals of a `per_item` quote are a sum of standalone prices, not a basket. Only a literal
                `true` enables it.
            items (list[TaxQuoteRequestItemsItem] | Unset):
    """

    cart_id: UUID | Unset = UNSET
    org_id: UUID | Unset = UNSET
    country: str | Unset = UNSET
    vat_number: str | Unset = UNSET
    cart_token: str | Unset = UNSET
    currency: str | Unset = UNSET
    per_item: bool | Unset = UNSET
    items: list[TaxQuoteRequestItemsItem] | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        cart_id: str | Unset = UNSET
        if not isinstance(self.cart_id, Unset):
            cart_id = str(self.cart_id)

        org_id: str | Unset = UNSET
        if not isinstance(self.org_id, Unset):
            org_id = str(self.org_id)

        country = self.country

        vat_number = self.vat_number

        cart_token = self.cart_token

        currency = self.currency

        per_item = self.per_item

        items: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.items, Unset):
            items = []
            for items_item_data in self.items:
                items_item = items_item_data.to_dict()
                items.append(items_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update({})
        if cart_id is not UNSET:
            field_dict["cart_id"] = cart_id
        if org_id is not UNSET:
            field_dict["org_id"] = org_id
        if country is not UNSET:
            field_dict["country"] = country
        if vat_number is not UNSET:
            field_dict["vat_number"] = vat_number
        if cart_token is not UNSET:
            field_dict["cart_token"] = cart_token
        if currency is not UNSET:
            field_dict["currency"] = currency
        if per_item is not UNSET:
            field_dict["per_item"] = per_item
        if items is not UNSET:
            field_dict["items"] = items

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.tax_quote_request_items_item import TaxQuoteRequestItemsItem  # noqa: PLC0415

        d = dict(src_dict)
        _cart_id = d.pop("cart_id", UNSET)
        cart_id: UUID | Unset
        if isinstance(_cart_id, Unset):
            cart_id = UNSET
        else:
            cart_id = UUID(_cart_id)

        _org_id = d.pop("org_id", UNSET)
        org_id: UUID | Unset
        if isinstance(_org_id, Unset):
            org_id = UNSET
        else:
            org_id = UUID(_org_id)

        country = d.pop("country", UNSET)

        vat_number = d.pop("vat_number", UNSET)

        cart_token = d.pop("cart_token", UNSET)

        currency = d.pop("currency", UNSET)

        per_item = d.pop("per_item", UNSET)

        _items = d.pop("items", UNSET)
        items: list[TaxQuoteRequestItemsItem] | Unset = UNSET
        if _items is not UNSET:
            items = []
            for items_item_data in _items:
                items_item = TaxQuoteRequestItemsItem.from_dict(items_item_data)

                items.append(items_item)

        tax_quote_request = cls(
            cart_id=cart_id,
            org_id=org_id,
            country=country,
            vat_number=vat_number,
            cart_token=cart_token,
            currency=currency,
            per_item=per_item,
            items=items,
        )

        tax_quote_request.additional_properties = d
        return tax_quote_request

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
