from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.marketplace_billing_mode import MarketplaceBillingMode
from ..types import UNSET, Unset

T = TypeVar("T", bound="MarketplacePackage")


@_attrs_define
class MarketplacePackage:
    """
    Attributes:
        id (UUID):
        name (str):
        description (str):
        price_minor (int): Integer MINOR units (CLAUDE.md §2.8). Never a float, never a decimal.
        currency (str):
        delivery_days (int):
        revisions_included (int): ⛔ `0` is a coherent offer — "no revisions" is a real thing to sell — so this is NOT
            nullable-means-unlimited. Contrast `auto_accept_days`, where null IS meaningful; the two are deliberately
            different.
        position (int):
        billing_mode (MarketplaceBillingMode | Unset): How an offer is charged (docs/82 §2a). A property of the OFFER,
            chosen by the seller from what the listing type permits — a $200 one-off audit and $150/month of link building
            sit side by side on one Zinn®. Some types genuinely cannot recur (a domain sale), which is why the type holds
            the permitted set.
        billing_interval (None | str | Unset): `monthly` or `annual`. Required for a `subscription` package and null for
            a `one_time` one — the database enforces the pairing. A subscription with no interval has no renewal date; a
            one-time package with one is one refactor from renewing something nobody sold as recurring.
        active (bool | Unset):
    """

    id: UUID
    name: str
    description: str
    price_minor: int
    currency: str
    delivery_days: int
    revisions_included: int
    position: int
    billing_mode: MarketplaceBillingMode | Unset = UNSET
    billing_interval: None | str | Unset = UNSET
    active: bool | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        name = self.name

        description = self.description

        price_minor = self.price_minor

        currency = self.currency

        delivery_days = self.delivery_days

        revisions_included = self.revisions_included

        position = self.position

        billing_mode: str | Unset = UNSET
        if not isinstance(self.billing_mode, Unset):
            billing_mode = self.billing_mode.value

        billing_interval: None | str | Unset
        if isinstance(self.billing_interval, Unset):
            billing_interval = UNSET
        else:
            billing_interval = self.billing_interval

        active = self.active

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "name": name,
                "description": description,
                "price_minor": price_minor,
                "currency": currency,
                "delivery_days": delivery_days,
                "revisions_included": revisions_included,
                "position": position,
            }
        )
        if billing_mode is not UNSET:
            field_dict["billing_mode"] = billing_mode
        if billing_interval is not UNSET:
            field_dict["billing_interval"] = billing_interval
        if active is not UNSET:
            field_dict["active"] = active

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        name = d.pop("name")

        description = d.pop("description")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        delivery_days = d.pop("delivery_days")

        revisions_included = d.pop("revisions_included")

        position = d.pop("position")

        _billing_mode = d.pop("billing_mode", UNSET)
        billing_mode: MarketplaceBillingMode | Unset
        if isinstance(_billing_mode, Unset):
            billing_mode = UNSET
        else:
            billing_mode = MarketplaceBillingMode(_billing_mode)

        def _parse_billing_interval(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        billing_interval = _parse_billing_interval(d.pop("billing_interval", UNSET))

        active = d.pop("active", UNSET)

        marketplace_package = cls(
            id=id,
            name=name,
            description=description,
            price_minor=price_minor,
            currency=currency,
            delivery_days=delivery_days,
            revisions_included=revisions_included,
            position=position,
            billing_mode=billing_mode,
            billing_interval=billing_interval,
            active=active,
        )

        marketplace_package.additional_properties = d
        return marketplace_package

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
