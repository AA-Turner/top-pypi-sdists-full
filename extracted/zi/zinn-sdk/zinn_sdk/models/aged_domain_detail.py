from __future__ import annotations

import datetime
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.aged_domain import AgedDomain
    from ..models.aged_domain_detail_price_local_type_0 import AgedDomainDetailPriceLocalType0
    from ..models.aged_domain_detail_transfer_fee_type_0 import AgedDomainDetailTransferFeeType0
    from ..models.aged_domain_live_check import AgedDomainLiveCheck


T = TypeVar("T", bound="AgedDomainDetail")


@_attrs_define
class AgedDomainDetail:
    """
    Attributes:
        id (UUID):
        domain (str):
        indexed (bool):
        categories (list[str]):
        price_minor (int): USD cents; supplier list price, no markup (D55).
        currency (str):
        available (bool):
        date_added_on (datetime.date | None): "History from" — when the supplier first recorded the domain.
        enquire_only (bool):
        price_local (AgedDomainDetailPriceLocalType0 | None): The USD price in the visitor's currency at the stored
            rate, for display only (the charge is USD).
        live (AgedDomainLiveCheck):
        shop_open (bool):
        hold_hours (int):
        wayback_url (str):
        similar (list[AgedDomain]):
        description (str | Unset):
        da (int | None | Unset):
        dr (int | None | Unset): Ahrefs domain rating of the name itself; null for a name under a shared (PSL private)
            zone such as `us.com`, whose feed figure is the zone's.
        tf (int | None | Unset):
        cf (int | None | Unset):
        rd (int | None | Unset):
        uniques (int | None | Unset):
        tld (str | Unset): The public suffix, PSL private section included (`.us.com`, `.co.uk`).
        language (str | Unset):
        language_label (str | Unset): `language` in the reader's language (`?locale=`, else the user's own); the
            supplier's English where no translation exists yet. Filters take `language`.
        category_labels (list[str] | Unset): `categories` in the reader's language, same order and length; the
            supplier's English per tag where no translation exists yet. Filters take `categories`.
        possible_use (str | Unset):
        added_year (int | None | Unset): Year the domain was first registered, or null when unknown. Never a value
            outside 1985..this year: the V1 feed's legacy column held a count, which is dropped.
        has_wiki (bool | Unset):
        has_gnews (bool | Unset):
        managed (bool | Unset): IDDOMAINS: true for a `.id` name — it is held for the buyer in our managed account
            (checkout destination `managed` only, no transfer fee, we renew it).
        transfer_fee (AgedDomainDetailTransferFeeType0 | None | Unset): AGEDORDER r6 (null for a managed `.id` name):
            the transfer-in fee line "move it into my Zinn® account" adds at checkout (our standard transfer-in price for
            the TLD, cart currency). Null: the TLD has no transfer price, so the domain can only be delivered by transfer
            code.
    """

    id: UUID
    domain: str
    indexed: bool
    categories: list[str]
    price_minor: int
    currency: str
    available: bool
    date_added_on: datetime.date | None
    enquire_only: bool
    price_local: AgedDomainDetailPriceLocalType0 | None
    live: AgedDomainLiveCheck
    shop_open: bool
    hold_hours: int
    wayback_url: str
    similar: list[AgedDomain]
    description: str | Unset = UNSET
    da: int | None | Unset = UNSET
    dr: int | None | Unset = UNSET
    tf: int | None | Unset = UNSET
    cf: int | None | Unset = UNSET
    rd: int | None | Unset = UNSET
    uniques: int | None | Unset = UNSET
    tld: str | Unset = UNSET
    language: str | Unset = UNSET
    language_label: str | Unset = UNSET
    category_labels: list[str] | Unset = UNSET
    possible_use: str | Unset = UNSET
    added_year: int | None | Unset = UNSET
    has_wiki: bool | Unset = UNSET
    has_gnews: bool | Unset = UNSET
    managed: bool | Unset = UNSET
    transfer_fee: AgedDomainDetailTransferFeeType0 | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.aged_domain_detail_price_local_type_0 import AgedDomainDetailPriceLocalType0  # noqa: PLC0415
        from ..models.aged_domain_detail_transfer_fee_type_0 import AgedDomainDetailTransferFeeType0  # noqa: PLC0415

        id = str(self.id)

        domain = self.domain

        indexed = self.indexed

        categories = self.categories

        price_minor = self.price_minor

        currency = self.currency

        available = self.available

        date_added_on: None | str
        if isinstance(self.date_added_on, datetime.date):
            date_added_on = self.date_added_on.isoformat()
        else:
            date_added_on = self.date_added_on

        enquire_only = self.enquire_only

        price_local: dict[str, Any] | None
        if isinstance(self.price_local, AgedDomainDetailPriceLocalType0):
            price_local = self.price_local.to_dict()
        else:
            price_local = self.price_local

        live = self.live.to_dict()

        shop_open = self.shop_open

        hold_hours = self.hold_hours

        wayback_url = self.wayback_url

        similar = []
        for similar_item_data in self.similar:
            similar_item = similar_item_data.to_dict()
            similar.append(similar_item)

        description = self.description

        da: int | None | Unset
        if isinstance(self.da, Unset):
            da = UNSET
        else:
            da = self.da

        dr: int | None | Unset
        if isinstance(self.dr, Unset):
            dr = UNSET
        else:
            dr = self.dr

        tf: int | None | Unset
        if isinstance(self.tf, Unset):
            tf = UNSET
        else:
            tf = self.tf

        cf: int | None | Unset
        if isinstance(self.cf, Unset):
            cf = UNSET
        else:
            cf = self.cf

        rd: int | None | Unset
        if isinstance(self.rd, Unset):
            rd = UNSET
        else:
            rd = self.rd

        uniques: int | None | Unset
        if isinstance(self.uniques, Unset):
            uniques = UNSET
        else:
            uniques = self.uniques

        tld = self.tld

        language = self.language

        language_label = self.language_label

        category_labels: list[str] | Unset = UNSET
        if not isinstance(self.category_labels, Unset):
            category_labels = self.category_labels

        possible_use = self.possible_use

        added_year: int | None | Unset
        if isinstance(self.added_year, Unset):
            added_year = UNSET
        else:
            added_year = self.added_year

        has_wiki = self.has_wiki

        has_gnews = self.has_gnews

        managed = self.managed

        transfer_fee: dict[str, Any] | None | Unset
        if isinstance(self.transfer_fee, Unset):
            transfer_fee = UNSET
        elif isinstance(self.transfer_fee, AgedDomainDetailTransferFeeType0):
            transfer_fee = self.transfer_fee.to_dict()
        else:
            transfer_fee = self.transfer_fee

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "id": id,
                "domain": domain,
                "indexed": indexed,
                "categories": categories,
                "price_minor": price_minor,
                "currency": currency,
                "available": available,
                "date_added_on": date_added_on,
                "enquire_only": enquire_only,
                "price_local": price_local,
                "live": live,
                "shop_open": shop_open,
                "hold_hours": hold_hours,
                "wayback_url": wayback_url,
                "similar": similar,
            }
        )
        if description is not UNSET:
            field_dict["description"] = description
        if da is not UNSET:
            field_dict["da"] = da
        if dr is not UNSET:
            field_dict["dr"] = dr
        if tf is not UNSET:
            field_dict["tf"] = tf
        if cf is not UNSET:
            field_dict["cf"] = cf
        if rd is not UNSET:
            field_dict["rd"] = rd
        if uniques is not UNSET:
            field_dict["uniques"] = uniques
        if tld is not UNSET:
            field_dict["tld"] = tld
        if language is not UNSET:
            field_dict["language"] = language
        if language_label is not UNSET:
            field_dict["language_label"] = language_label
        if category_labels is not UNSET:
            field_dict["category_labels"] = category_labels
        if possible_use is not UNSET:
            field_dict["possible_use"] = possible_use
        if added_year is not UNSET:
            field_dict["added_year"] = added_year
        if has_wiki is not UNSET:
            field_dict["has_wiki"] = has_wiki
        if has_gnews is not UNSET:
            field_dict["has_gnews"] = has_gnews
        if managed is not UNSET:
            field_dict["managed"] = managed
        if transfer_fee is not UNSET:
            field_dict["transfer_fee"] = transfer_fee

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.aged_domain import AgedDomain  # noqa: PLC0415
        from ..models.aged_domain_detail_price_local_type_0 import AgedDomainDetailPriceLocalType0  # noqa: PLC0415
        from ..models.aged_domain_detail_transfer_fee_type_0 import AgedDomainDetailTransferFeeType0  # noqa: PLC0415
        from ..models.aged_domain_live_check import AgedDomainLiveCheck  # noqa: PLC0415

        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        indexed = d.pop("indexed")

        categories = cast(list[str], d.pop("categories"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        available = d.pop("available")

        def _parse_date_added_on(data: object) -> datetime.date | None:
            if data is None:
                return data
            try:
                if not isinstance(data, str):
                    raise TypeError()
                date_added_on_type_0 = datetime.date.fromisoformat(data)

                return date_added_on_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(datetime.date | None, data)

        date_added_on = _parse_date_added_on(d.pop("date_added_on"))

        enquire_only = d.pop("enquire_only")

        def _parse_price_local(data: object) -> AgedDomainDetailPriceLocalType0 | None:
            if data is None:
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                price_local_type_0 = AgedDomainDetailPriceLocalType0.from_dict(data)

                return price_local_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgedDomainDetailPriceLocalType0 | None, data)

        price_local = _parse_price_local(d.pop("price_local"))

        live = AgedDomainLiveCheck.from_dict(d.pop("live"))

        shop_open = d.pop("shop_open")

        hold_hours = d.pop("hold_hours")

        wayback_url = d.pop("wayback_url")

        similar = []
        _similar = d.pop("similar")
        for similar_item_data in _similar:
            similar_item = AgedDomain.from_dict(similar_item_data)

            similar.append(similar_item)

        description = d.pop("description", UNSET)

        def _parse_da(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        da = _parse_da(d.pop("da", UNSET))

        def _parse_dr(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        dr = _parse_dr(d.pop("dr", UNSET))

        def _parse_tf(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        tf = _parse_tf(d.pop("tf", UNSET))

        def _parse_cf(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        cf = _parse_cf(d.pop("cf", UNSET))

        def _parse_rd(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        rd = _parse_rd(d.pop("rd", UNSET))

        def _parse_uniques(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        uniques = _parse_uniques(d.pop("uniques", UNSET))

        tld = d.pop("tld", UNSET)

        language = d.pop("language", UNSET)

        language_label = d.pop("language_label", UNSET)

        category_labels = cast(list[str], d.pop("category_labels", UNSET))

        possible_use = d.pop("possible_use", UNSET)

        def _parse_added_year(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        added_year = _parse_added_year(d.pop("added_year", UNSET))

        has_wiki = d.pop("has_wiki", UNSET)

        has_gnews = d.pop("has_gnews", UNSET)

        managed = d.pop("managed", UNSET)

        def _parse_transfer_fee(data: object) -> AgedDomainDetailTransferFeeType0 | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                transfer_fee_type_0 = AgedDomainDetailTransferFeeType0.from_dict(data)

                return transfer_fee_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(AgedDomainDetailTransferFeeType0 | None | Unset, data)

        transfer_fee = _parse_transfer_fee(d.pop("transfer_fee", UNSET))

        aged_domain_detail = cls(
            id=id,
            domain=domain,
            indexed=indexed,
            categories=categories,
            price_minor=price_minor,
            currency=currency,
            available=available,
            date_added_on=date_added_on,
            enquire_only=enquire_only,
            price_local=price_local,
            live=live,
            shop_open=shop_open,
            hold_hours=hold_hours,
            wayback_url=wayback_url,
            similar=similar,
            description=description,
            da=da,
            dr=dr,
            tf=tf,
            cf=cf,
            rd=rd,
            uniques=uniques,
            tld=tld,
            language=language,
            language_label=language_label,
            category_labels=category_labels,
            possible_use=possible_use,
            added_year=added_year,
            has_wiki=has_wiki,
            has_gnews=has_gnews,
            managed=managed,
            transfer_fee=transfer_fee,
        )

        aged_domain_detail.additional_properties = d
        return aged_domain_detail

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
