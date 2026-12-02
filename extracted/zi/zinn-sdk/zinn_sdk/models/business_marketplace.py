from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.business_marketplace_charged_by_currency_item import BusinessMarketplaceChargedByCurrencyItem


T = TypeVar("T", bound="BusinessMarketplace")


@_attrs_define
class BusinessMarketplace:
    """The marketplace's own numbers. ⛔ `gross_minor` is what BUYERS paid and is **not** platform revenue;
    `commission_minor` is. The platform is merchant of record on every marketplace sale but keeps the commission, so
    adding gross to hosting MRR would overstate platform revenue by roughly the inverse of the take rate.

        Attributes:
            currency (str):
            sales (int):
            gross_minor (int):
            commission_minor (int):
            vendor_net_minor (int):
            accepted (int): Sales that reached `accepted` — the terminal state that releases the money.
            refunded (int):
            disputed (int):
            in_flight (int):
            active_vendors (int):
            buyers (int):
            take_rate (str): Commission ÷ THIRD-PARTY gross. Our own sales carry no commission and are excluded from the
                denominator.
            average_order_minor (int):
            by_listing_type (list[list[Any]]): `[listing_type_code, sales, gross_minor, commission_minor]`, biggest first.
            fx_difference_minor (int | Unset): L66 (docs/82 §2-fx) — the platform's net FX gain (+) / loss (-) in `currency`
                on sales charged in EUR/GBP while the payable stayed USD. Other income, not commission.
            charged_by_currency (list[BusinessMarketplaceChargedByCurrencyItem] | Unset): Sales charged in a currency other
                than the listing's, ex-tax, by charged currency.
            first_party_gross_minor (int | Unset): Of `gross_minor`, what buyers paid for listings the platform itself sells
                (`commission_source: first_party`). No vendor is paid and no commission is taken, so on these the WHOLE gross is
                platform revenue — the one case where "gross is not our revenue" is false (W39-U, 2026-09-05).
            third_party_gross_minor (int | Unset): `gross_minor` minus the first-party part — the only gross a commission is
                a cut of.
            platform_revenue_minor (int | Unset): `first_party_gross_minor + commission_minor` — what the marketplace earned
                the platform.
    """

    currency: str
    sales: int
    gross_minor: int
    commission_minor: int
    vendor_net_minor: int
    accepted: int
    refunded: int
    disputed: int
    in_flight: int
    active_vendors: int
    buyers: int
    take_rate: str
    average_order_minor: int
    by_listing_type: list[list[Any]]
    fx_difference_minor: int | Unset = UNSET
    charged_by_currency: list[BusinessMarketplaceChargedByCurrencyItem] | Unset = UNSET
    first_party_gross_minor: int | Unset = UNSET
    third_party_gross_minor: int | Unset = UNSET
    platform_revenue_minor: int | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        currency = self.currency

        sales = self.sales

        gross_minor = self.gross_minor

        commission_minor = self.commission_minor

        vendor_net_minor = self.vendor_net_minor

        accepted = self.accepted

        refunded = self.refunded

        disputed = self.disputed

        in_flight = self.in_flight

        active_vendors = self.active_vendors

        buyers = self.buyers

        take_rate = self.take_rate

        average_order_minor = self.average_order_minor

        by_listing_type = []
        for by_listing_type_item_data in self.by_listing_type:
            by_listing_type_item = by_listing_type_item_data

            by_listing_type.append(by_listing_type_item)

        fx_difference_minor = self.fx_difference_minor

        charged_by_currency: list[dict[str, Any]] | Unset = UNSET
        if not isinstance(self.charged_by_currency, Unset):
            charged_by_currency = []
            for charged_by_currency_item_data in self.charged_by_currency:
                charged_by_currency_item = charged_by_currency_item_data.to_dict()
                charged_by_currency.append(charged_by_currency_item)

        first_party_gross_minor = self.first_party_gross_minor

        third_party_gross_minor = self.third_party_gross_minor

        platform_revenue_minor = self.platform_revenue_minor

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "currency": currency,
                "sales": sales,
                "gross_minor": gross_minor,
                "commission_minor": commission_minor,
                "vendor_net_minor": vendor_net_minor,
                "accepted": accepted,
                "refunded": refunded,
                "disputed": disputed,
                "in_flight": in_flight,
                "active_vendors": active_vendors,
                "buyers": buyers,
                "take_rate": take_rate,
                "average_order_minor": average_order_minor,
                "by_listing_type": by_listing_type,
            }
        )
        if fx_difference_minor is not UNSET:
            field_dict["fx_difference_minor"] = fx_difference_minor
        if charged_by_currency is not UNSET:
            field_dict["charged_by_currency"] = charged_by_currency
        if first_party_gross_minor is not UNSET:
            field_dict["first_party_gross_minor"] = first_party_gross_minor
        if third_party_gross_minor is not UNSET:
            field_dict["third_party_gross_minor"] = third_party_gross_minor
        if platform_revenue_minor is not UNSET:
            field_dict["platform_revenue_minor"] = platform_revenue_minor

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.business_marketplace_charged_by_currency_item import BusinessMarketplaceChargedByCurrencyItem  # noqa: PLC0415

        d = dict(src_dict)
        currency = d.pop("currency")

        sales = d.pop("sales")

        gross_minor = d.pop("gross_minor")

        commission_minor = d.pop("commission_minor")

        vendor_net_minor = d.pop("vendor_net_minor")

        accepted = d.pop("accepted")

        refunded = d.pop("refunded")

        disputed = d.pop("disputed")

        in_flight = d.pop("in_flight")

        active_vendors = d.pop("active_vendors")

        buyers = d.pop("buyers")

        take_rate = d.pop("take_rate")

        average_order_minor = d.pop("average_order_minor")

        by_listing_type = []
        _by_listing_type = d.pop("by_listing_type")
        for by_listing_type_item_data in _by_listing_type:
            by_listing_type_item = cast(list[Any], by_listing_type_item_data)

            by_listing_type.append(by_listing_type_item)

        fx_difference_minor = d.pop("fx_difference_minor", UNSET)

        _charged_by_currency = d.pop("charged_by_currency", UNSET)
        charged_by_currency: list[BusinessMarketplaceChargedByCurrencyItem] | Unset = UNSET
        if _charged_by_currency is not UNSET:
            charged_by_currency = []
            for charged_by_currency_item_data in _charged_by_currency:
                charged_by_currency_item = BusinessMarketplaceChargedByCurrencyItem.from_dict(
                    charged_by_currency_item_data
                )

                charged_by_currency.append(charged_by_currency_item)

        first_party_gross_minor = d.pop("first_party_gross_minor", UNSET)

        third_party_gross_minor = d.pop("third_party_gross_minor", UNSET)

        platform_revenue_minor = d.pop("platform_revenue_minor", UNSET)

        business_marketplace = cls(
            currency=currency,
            sales=sales,
            gross_minor=gross_minor,
            commission_minor=commission_minor,
            vendor_net_minor=vendor_net_minor,
            accepted=accepted,
            refunded=refunded,
            disputed=disputed,
            in_flight=in_flight,
            active_vendors=active_vendors,
            buyers=buyers,
            take_rate=take_rate,
            average_order_minor=average_order_minor,
            by_listing_type=by_listing_type,
            fx_difference_minor=fx_difference_minor,
            charged_by_currency=charged_by_currency,
            first_party_gross_minor=first_party_gross_minor,
            third_party_gross_minor=third_party_gross_minor,
            platform_revenue_minor=platform_revenue_minor,
        )

        business_marketplace.additional_properties = d
        return business_marketplace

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
