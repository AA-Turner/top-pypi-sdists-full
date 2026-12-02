from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_domain_item import PartnerDomainItem


T = TypeVar("T", bound="PartnerDomainOrderCreate")


@_attrs_define
class PartnerDomainOrderCreate:
    """
    Attributes:
        return_url (str): Where the customer's browser goes once the order is paid. `https`, on a host allowlisted for
            your programme (exact match, default port, no userinfo).
        cancel_url (str): Where the browser goes if the customer leaves without paying. Same rules.
        items (list[PartnerDomainItem]):
        currency (str):
        locale (str | Unset): The language the payment page opens in. Default: 'en'.
        billing_country (str | Unset): Overrides the country on the customer's billing profile for this order.
    """

    return_url: str
    cancel_url: str
    items: list[PartnerDomainItem]
    currency: str
    locale: str | Unset = "en"
    billing_country: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return_url = self.return_url

        cancel_url = self.cancel_url

        items = []
        for items_item_data in self.items:
            items_item = items_item_data.to_dict()
            items.append(items_item)

        currency = self.currency

        locale = self.locale

        billing_country = self.billing_country

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "return_url": return_url,
                "cancel_url": cancel_url,
                "items": items,
                "currency": currency,
            }
        )
        if locale is not UNSET:
            field_dict["locale"] = locale
        if billing_country is not UNSET:
            field_dict["billing_country"] = billing_country

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_domain_item import PartnerDomainItem  # noqa: PLC0415

        d = dict(src_dict)
        return_url = d.pop("return_url")

        cancel_url = d.pop("cancel_url")

        items = []
        _items = d.pop("items")
        for items_item_data in _items:
            items_item = PartnerDomainItem.from_dict(items_item_data)

            items.append(items_item)

        currency = d.pop("currency")

        locale = d.pop("locale", UNSET)

        billing_country = d.pop("billing_country", UNSET)

        partner_domain_order_create = cls(
            return_url=return_url,
            cancel_url=cancel_url,
            items=items,
            currency=currency,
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
