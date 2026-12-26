from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast
from uuid import UUID

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgedDomain")


@_attrs_define
class AgedDomain:
    """
    Attributes:
        id (UUID):
        domain (str):
        indexed (bool):
        categories (list[str]):
        price_minor (int): USD cents; supplier list price, no markup (D55).
        currency (str):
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
    """

    id: UUID
    domain: str
    indexed: bool
    categories: list[str]
    price_minor: int
    currency: str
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
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        id = str(self.id)

        domain = self.domain

        indexed = self.indexed

        categories = self.categories

        price_minor = self.price_minor

        currency = self.currency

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

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        id = UUID(d.pop("id"))

        domain = d.pop("domain")

        indexed = d.pop("indexed")

        categories = cast(list[str], d.pop("categories"))

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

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

        aged_domain = cls(
            id=id,
            domain=domain,
            indexed=indexed,
            categories=categories,
            price_minor=price_minor,
            currency=currency,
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
        )

        aged_domain.additional_properties = d
        return aged_domain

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
