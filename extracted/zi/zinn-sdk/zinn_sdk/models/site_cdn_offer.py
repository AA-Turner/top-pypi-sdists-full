from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.site_cdn_offer_kind import SiteCdnOfferKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="SiteCdnOffer")


@_attrs_define
class SiteCdnOffer:
    """One CDN, as it is sold on one product line. `vendor` and `label` are **absent** on a managed line rather than blank
    — the name must not reach the client at all.

        Attributes:
            kind (SiteCdnOfferKind): `included` is bundled with the plan; `flat` is a fixed monthly price for a bounded
                allowance; `metered` is charged per gigabyte against prepaid credit; `byo` is the customer's own account and
                their own bill.
            included (bool): Whether choosing this costs the customer nothing extra from us.
            vendor (str | Unset): Machine key. Omitted wherever `label` is omitted.
            label (str | Unset): The customer-facing network name. Present only on Footprint-Free (where the customer picks
                the network) and for the customer's own (BYO) account; omitted on every other line, where no supplier is named
                and the dashboard shows Premium CDN.
            price_per_gb_micros (int | Unset): Present only on a `metered` offer. Micros of USD per gigabyte — a millionth
                of a dollar, because a per-GB rate does not fit in cents without rounding error.
            price_region (str | Unset): Which region band `price_per_gb_micros` is quoted for.
            monthly_from_minor (int | Unset): Present only on the create wizard's Enterprise-grade CDN (CloudFront) offer:
                the cheapest monthly rung on sale to this organisation, in minor units of `monthly_from_currency` (the price the
                rung's checkout charges).
            monthly_rungs (int | Unset): Present with `monthly_from_minor`: how many monthly rungs are on sale to this
                organisation. More than one means `monthly_from_minor` is a "from" price.
            monthly_from_currency (str | Unset): Present with `monthly_from_minor`: its ISO currency, the organisation's
                billing currency (the one the rung's checkout charges).
    """

    kind: SiteCdnOfferKind
    included: bool
    vendor: str | Unset = UNSET
    label: str | Unset = UNSET
    price_per_gb_micros: int | Unset = UNSET
    price_region: str | Unset = UNSET
    monthly_from_minor: int | Unset = UNSET
    monthly_rungs: int | Unset = UNSET
    monthly_from_currency: str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        kind = self.kind.value

        included = self.included

        vendor = self.vendor

        label = self.label

        price_per_gb_micros = self.price_per_gb_micros

        price_region = self.price_region

        monthly_from_minor = self.monthly_from_minor

        monthly_rungs = self.monthly_rungs

        monthly_from_currency = self.monthly_from_currency

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "kind": kind,
                "included": included,
            }
        )
        if vendor is not UNSET:
            field_dict["vendor"] = vendor
        if label is not UNSET:
            field_dict["label"] = label
        if price_per_gb_micros is not UNSET:
            field_dict["price_per_gb_micros"] = price_per_gb_micros
        if price_region is not UNSET:
            field_dict["price_region"] = price_region
        if monthly_from_minor is not UNSET:
            field_dict["monthly_from_minor"] = monthly_from_minor
        if monthly_rungs is not UNSET:
            field_dict["monthly_rungs"] = monthly_rungs
        if monthly_from_currency is not UNSET:
            field_dict["monthly_from_currency"] = monthly_from_currency

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        kind = SiteCdnOfferKind(d.pop("kind"))

        included = d.pop("included")

        vendor = d.pop("vendor", UNSET)

        label = d.pop("label", UNSET)

        price_per_gb_micros = d.pop("price_per_gb_micros", UNSET)

        price_region = d.pop("price_region", UNSET)

        monthly_from_minor = d.pop("monthly_from_minor", UNSET)

        monthly_rungs = d.pop("monthly_rungs", UNSET)

        monthly_from_currency = d.pop("monthly_from_currency", UNSET)

        site_cdn_offer = cls(
            kind=kind,
            included=included,
            vendor=vendor,
            label=label,
            price_per_gb_micros=price_per_gb_micros,
            price_region=price_region,
            monthly_from_minor=monthly_from_minor,
            monthly_rungs=monthly_rungs,
            monthly_from_currency=monthly_from_currency,
        )

        site_cdn_offer.additional_properties = d
        return site_cdn_offer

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
