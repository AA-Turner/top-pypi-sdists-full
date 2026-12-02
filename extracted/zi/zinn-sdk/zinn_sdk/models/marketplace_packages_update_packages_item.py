from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_billing_mode import MarketplaceBillingMode
from ..models.marketplace_packages_update_packages_item_billing_interval import (
    MarketplacePackagesUpdatePackagesItemBillingInterval,
)
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePackagesUpdatePackagesItem")


@_attrs_define
class MarketplacePackagesUpdatePackagesItem:
    """
    Attributes:
        name (str):
        price_minor (int):
        description (str | Unset):
        currency (str | Unset):
        delivery_days (int | Unset):
        revisions_included (int | Unset):
        billing_mode (MarketplaceBillingMode | Unset): How an offer is charged (docs/82 §2a). A property of the OFFER,
            chosen by the seller from what the listing type permits — a $200 one-off audit and $150/month of link building
            sit side by side on one Zinn®. Some types genuinely cannot recur (a domain sale), which is why the type holds
            the permitted set.
        billing_interval (MarketplacePackagesUpdatePackagesItemBillingInterval | Unset):
    """

    name: str
    price_minor: int
    description: str | Unset = UNSET
    currency: str | Unset = UNSET
    delivery_days: int | Unset = UNSET
    revisions_included: int | Unset = UNSET
    billing_mode: MarketplaceBillingMode | Unset = UNSET
    billing_interval: MarketplacePackagesUpdatePackagesItemBillingInterval | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        price_minor = self.price_minor

        description = self.description

        currency = self.currency

        delivery_days = self.delivery_days

        revisions_included = self.revisions_included

        billing_mode: str | Unset = UNSET
        if not isinstance(self.billing_mode, Unset):
            billing_mode = self.billing_mode.value

        billing_interval: str | Unset = UNSET
        if not isinstance(self.billing_interval, Unset):
            billing_interval = self.billing_interval.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "price_minor": price_minor,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if currency is not UNSET:
            field_dict["currency"] = currency
        if delivery_days is not UNSET:
            field_dict["delivery_days"] = delivery_days
        if revisions_included is not UNSET:
            field_dict["revisions_included"] = revisions_included
        if billing_mode is not UNSET:
            field_dict["billing_mode"] = billing_mode
        if billing_interval is not UNSET:
            field_dict["billing_interval"] = billing_interval

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        price_minor = d.pop("price_minor")

        description = d.pop("description", UNSET)

        currency = d.pop("currency", UNSET)

        delivery_days = d.pop("delivery_days", UNSET)

        revisions_included = d.pop("revisions_included", UNSET)

        _billing_mode = d.pop("billing_mode", UNSET)
        billing_mode: MarketplaceBillingMode | Unset
        if isinstance(_billing_mode, Unset):
            billing_mode = UNSET
        else:
            billing_mode = MarketplaceBillingMode(_billing_mode)

        _billing_interval = d.pop("billing_interval", UNSET)
        billing_interval: MarketplacePackagesUpdatePackagesItemBillingInterval | Unset
        if isinstance(_billing_interval, Unset):
            billing_interval = UNSET
        else:
            billing_interval = MarketplacePackagesUpdatePackagesItemBillingInterval(_billing_interval)

        marketplace_packages_update_packages_item = cls(
            name=name,
            price_minor=price_minor,
            description=description,
            currency=currency,
            delivery_days=delivery_days,
            revisions_included=revisions_included,
            billing_mode=billing_mode,
            billing_interval=billing_interval,
        )

        marketplace_packages_update_packages_item.additional_properties = d
        return marketplace_packages_update_packages_item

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
