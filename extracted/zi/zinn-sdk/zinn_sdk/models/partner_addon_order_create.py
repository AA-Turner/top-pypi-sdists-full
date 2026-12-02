from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.partner_addon_order_create_addons_item import PartnerAddonOrderCreateAddonsItem


T = TypeVar("T", bound="PartnerAddonOrderCreate")


@_attrs_define
class PartnerAddonOrderCreate:
    """
    Attributes:
        site_id (UUID): The customer's site the add-ons are for. Its product line decides what is sold.
        currency (str):
        addons (list[PartnerAddonOrderCreateAddonsItem]):
        return_url (str): As on a domain order.
        cancel_url (str): As on a domain order.
        billing_country (str | Unset): Overrides the country on the customer's billing profile for this order.
        locale (str | Unset): The language the payment page opens in. Default: 'en'.
    """

    site_id: UUID
    currency: str
    addons: list[PartnerAddonOrderCreateAddonsItem]
    return_url: str
    cancel_url: str
    billing_country: str | Unset = UNSET
    locale: str | Unset = "en"
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        site_id = str(self.site_id)

        currency = self.currency

        addons = []
        for addons_item_data in self.addons:
            addons_item = addons_item_data.to_dict()
            addons.append(addons_item)

        return_url = self.return_url

        cancel_url = self.cancel_url

        billing_country = self.billing_country

        locale = self.locale

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "site_id": site_id,
                "currency": currency,
                "addons": addons,
                "return_url": return_url,
                "cancel_url": cancel_url,
            }
        )
        if billing_country is not UNSET:
            field_dict["billing_country"] = billing_country
        if locale is not UNSET:
            field_dict["locale"] = locale

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.partner_addon_order_create_addons_item import PartnerAddonOrderCreateAddonsItem  # noqa: PLC0415

        d = dict(src_dict)
        site_id = UUID(d.pop("site_id"))

        currency = d.pop("currency")

        addons = []
        _addons = d.pop("addons")
        for addons_item_data in _addons:
            addons_item = PartnerAddonOrderCreateAddonsItem.from_dict(addons_item_data)

            addons.append(addons_item)

        return_url = d.pop("return_url")

        cancel_url = d.pop("cancel_url")

        billing_country = d.pop("billing_country", UNSET)

        locale = d.pop("locale", UNSET)

        partner_addon_order_create = cls(
            site_id=site_id,
            currency=currency,
            addons=addons,
            return_url=return_url,
            cancel_url=cancel_url,
            billing_country=billing_country,
            locale=locale,
        )

        partner_addon_order_create.additional_properties = d
        return partner_addon_order_create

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
