from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="AgedDomainPublicSummarySampleItem")


@_attrs_define
class AgedDomainPublicSummarySampleItem:
    """
    Attributes:
        masked_domain (str):  Example: e••••••••••••••t.com.
        tld (str):
        language (str):
        dr (int):
        price_minor (int):
        currency (str):
        da (int | None | Unset):
        tf (int | None | Unset):
        cf (int | None | Unset):
        rd (int | None | Unset):
        added_year (int | None | Unset):
    """

    masked_domain: str
    tld: str
    language: str
    dr: int
    price_minor: int
    currency: str
    da: int | None | Unset = UNSET
    tf: int | None | Unset = UNSET
    cf: int | None | Unset = UNSET
    rd: int | None | Unset = UNSET
    added_year: int | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        masked_domain = self.masked_domain

        tld = self.tld

        language = self.language

        dr = self.dr

        price_minor = self.price_minor

        currency = self.currency

        da: int | None | Unset
        if isinstance(self.da, Unset):
            da = UNSET
        else:
            da = self.da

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

        added_year: int | None | Unset
        if isinstance(self.added_year, Unset):
            added_year = UNSET
        else:
            added_year = self.added_year

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "masked_domain": masked_domain,
                "tld": tld,
                "language": language,
                "dr": dr,
                "price_minor": price_minor,
                "currency": currency,
            }
        )
        if da is not UNSET:
            field_dict["da"] = da
        if tf is not UNSET:
            field_dict["tf"] = tf
        if cf is not UNSET:
            field_dict["cf"] = cf
        if rd is not UNSET:
            field_dict["rd"] = rd
        if added_year is not UNSET:
            field_dict["added_year"] = added_year

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        masked_domain = d.pop("masked_domain")

        tld = d.pop("tld")

        language = d.pop("language")

        dr = d.pop("dr")

        price_minor = d.pop("price_minor")

        currency = d.pop("currency")

        def _parse_da(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        da = _parse_da(d.pop("da", UNSET))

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

        def _parse_added_year(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        added_year = _parse_added_year(d.pop("added_year", UNSET))

        aged_domain_public_summary_sample_item = cls(
            masked_domain=masked_domain,
            tld=tld,
            language=language,
            dr=dr,
            price_minor=price_minor,
            currency=currency,
            da=da,
            tf=tf,
            cf=cf,
            rd=rd,
            added_year=added_year,
        )

        aged_domain_public_summary_sample_item.additional_properties = d
        return aged_domain_public_summary_sample_item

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
