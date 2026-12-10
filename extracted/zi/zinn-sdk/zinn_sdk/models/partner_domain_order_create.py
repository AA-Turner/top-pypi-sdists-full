from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.partner_domain_order_create_settlement import PartnerDomainOrderCreateSettlement
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_domain_item import PartnerDomainItem


T = TypeVar("T", bound="PartnerDomainOrderCreate")


@_attrs_define
class PartnerDomainOrderCreate:
    """
    Attributes:
        items (list[PartnerDomainItem]):
        currency (str):
        settlement (PartnerDomainOrderCreateSettlement | Unset): `customer` (default): the customer pays on `pay_url`,
            and `return_url` + `cancel_url` are required. `partner`: you settle on account — the order is paid at once, no
            `pay_url`, no charge, no customer invoice; it is billed to you on the monthly partner statement. Only when
            `domain_orders.partner_settlement` is true on `getPartnerCapabilities`, else a `422` with `details[].code`
            `settlement_not_enabled`. Default: PartnerDomainOrderCreateSettlement.CUSTOMER.
        dry_run (bool | Unset): Price the order exactly as it would be placed — the same catalogue, discount, tax and
            free-transfer guards — and return the quote with `200`. Nothing is placed, reserved or charged, and no row is
            written. Default: False.
        return_url (str | Unset): Where the customer's browser goes once the order is paid. `https`, on a host
            allowlisted for your programme (exact match, default port, no userinfo). Required unless `settlement` is
            `partner` or `dry_run` is true.
        cancel_url (str | Unset): Where the browser goes if the customer leaves without paying. Same rules.
        locale (str | Unset): The language the payment page opens in. Default: 'en'.
        billing_country (str | Unset): Overrides the country on the customer's billing profile for this order.
    """

    items: list[PartnerDomainItem]
    currency: str
    settlement: PartnerDomainOrderCreateSettlement | Unset = PartnerDomainOrderCreateSettlement.CUSTOMER
    dry_run: bool | Unset = False
    return_url: str | Unset = UNSET
    cancel_url: str | Unset = UNSET
    locale: str | Unset = "en"
    billing_country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        currency = self.currency

        settlement: str | Unset = UNSET
        if not isinstance(self.settlement, Unset):
            settlement = self.settlement.value

        dry_run = self.dry_run

        return_url = self.return_url

        cancel_url = self.cancel_url

        locale = self.locale

        billing_country = self.billing_country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "items": items,
                "currency": currency,
            }
        )
        if settlement is not UNSET:
            field_dict["settlement"] = settlement
        if dry_run is not UNSET:
            field_dict["dry_run"] = dry_run
        if return_url is not UNSET:
            field_dict["return_url"] = return_url
        if cancel_url is not UNSET:
            field_dict["cancel_url"] = cancel_url
        if locale is not UNSET:
            field_dict["locale"] = locale
        if billing_country is not UNSET:
            field_dict["billing_country"] = billing_country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_domain_item import PartnerDomainItem  # noqa: PLC0415

        d = dict(src_dict)
        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = PartnerDomainItem.from_dict(items_item_data)

            items.append(items_item)

        currency = d.pop("currency")

        _settlement = d.pop("settlement", UNSET)
        settlement: PartnerDomainOrderCreateSettlement | Unset
        if isinstance(_settlement, Unset):
            settlement = UNSET
        else:
            settlement = PartnerDomainOrderCreateSettlement(_settlement)

        dry_run = d.pop("dry_run", UNSET)

        return_url = d.pop("return_url", UNSET)

        cancel_url = d.pop("cancel_url", UNSET)

        locale = d.pop("locale", UNSET)

        billing_country = d.pop("billing_country", UNSET)

        partner_domain_order_create = cls(
            items=items,
            currency=currency,
            settlement=settlement,
            dry_run=dry_run,
            return_url=return_url,
            cancel_url=cancel_url,
            locale=locale,
            billing_country=billing_country,
        )

        partner_domain_order_create.additional_properties = d
        return partner_domain_order_create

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
